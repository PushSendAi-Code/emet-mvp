"""Markdown corpus -> heading-aware chunks -> embeddings -> cosine retrieval."""
import hashlib
import json
import re

import numpy as np

from .config import (CORPUS_DIR, DEFAULT_AUTHORITY, INDEX_CACHE, RELEVANCE_FLOOR,
                     SOURCE_AUTHORITY, TOP_K)
from .llm import embed


def _split_markdown(text: str):
    """Split on ## / ### headings so each chunk is one coherent clause or section."""
    parts = re.split(r"\n(?=#{2,3} )", text)
    chunks, buf = [], ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        # Merge very short sections into the next one rather than embedding a bare heading.
        if len(part) < 200:
            buf += part + "\n\n"
            continue
        chunks.append((buf + part).strip())
        buf = ""
    if buf.strip():
        if chunks:
            chunks[-1] = chunks[-1] + "\n\n" + buf.strip()
        else:
            chunks.append(buf.strip())
    return chunks


def _doc_title(text: str, fallback: str) -> str:
    m = re.search(r"^#\s+(.+)$", text, re.M)
    return m.group(1).strip() if m else fallback


def _corpus_fingerprint(files):
    h = hashlib.sha256()
    for f in files:
        h.update(f.name.encode())
        h.update(str(f.stat().st_mtime_ns).encode())
    return h.hexdigest()


class Index:
    def __init__(self):
        self.chunks = []      # {id, doc, title, section, text, authority}
        self.matrix = None    # (n, d) L2-normalized

    def build(self, force=False):
        files = sorted(CORPUS_DIR.glob("*.md"))
        if not files:
            raise RuntimeError(f"No .md files found in {CORPUS_DIR}")
        fingerprint = _corpus_fingerprint(files)

        if not force and INDEX_CACHE.exists():
            cached = json.loads(INDEX_CACHE.read_text())
            if cached.get("fingerprint") == fingerprint:
                self.chunks = cached["chunks"]
                self.matrix = np.array(cached["vectors"], dtype=np.float32)
                return self

        chunks = []
        for f in files:
            text = f.read_text()
            title = _doc_title(text, f.stem)
            authority = SOURCE_AUTHORITY.get(f.name, DEFAULT_AUTHORITY)
            for piece in _split_markdown(text):
                heading = re.search(r"^#{2,3}\s+(.+)$", piece, re.M)
                chunks.append({
                    "id": f"S{len(chunks) + 1}",
                    "doc": f.name,
                    "title": title,
                    "section": heading.group(1).strip() if heading else "",
                    "text": piece,
                    "authority": authority,
                })

        vectors = embed([f"{c['title']}\n{c['text']}" for c in chunks], input_type="passage")
        self.chunks = chunks
        self.matrix = _normalize(np.array(vectors, dtype=np.float32))
        INDEX_CACHE.write_text(json.dumps({
            "fingerprint": fingerprint,
            "chunks": chunks,
            "vectors": self.matrix.tolist(),
        }))
        return self

    def search(self, query: str, k: int = TOP_K):
        qv = _normalize(np.array(embed([query], input_type="query"), dtype=np.float32))[0]
        sims = self.matrix @ qv
        order = np.argsort(-sims)[:k]
        hits = []
        for rank, i in enumerate(order):
            c = dict(self.chunks[int(i)])
            c["similarity"] = float(sims[int(i)])
            c["rank"] = rank + 1
            hits.append(c)
        return hits


def _normalize(m: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(m, axis=-1, keepdims=True)
    return m / np.clip(norms, 1e-9, None)


def is_out_of_scope(hits) -> bool:
    """True when nothing in the governed corpus is relevant to the question."""
    return not hits or hits[0]["similarity"] < RELEVANCE_FLOOR
