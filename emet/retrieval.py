"""Corpus -> chunks -> pgvector -> cosine retrieval.

Retrieval is not a feature alongside verification. It is what MAKES verification
possible: you cannot check a claim without a ground truth to check it against.
No corpus, no verdict, no product.
"""
import re

from sqlalchemy import delete, select

from .config import (CORPUS_DIR, DEFAULT_AUTHORITY, RELEVANCE_FLOOR,
                     SOURCE_AUTHORITY, TOP_K)
from .db import session
from .models import Chunk
from .providers import embed


def _split_markdown(text: str) -> list[str]:
    """Split on ## / ### headings so each chunk is one coherent clause or section."""
    parts = re.split(r"\n(?=#{2,3} )", text)
    chunks, buf = [], ""
    for part in parts:
        part = part.strip()
        if not part:
            continue
        # Merge very short sections forward rather than embedding a bare heading.
        if len(part) < 200:
            buf += part + "\n\n"
            continue
        chunks.append((buf + part).strip())
        buf = ""
    if buf.strip():
        if chunks:
            chunks[-1] += "\n\n" + buf.strip()
        else:
            chunks.append(buf.strip())
    return chunks


# nomic-embed-text is an instruction-tuned embedder: it REQUIRES a task prefix, and
# without one the vector space is uncalibrated. Measured on this corpus, the prefixes
# widen the gap between answerable and out-of-corpus questions from 0.070 to 0.093 —
# a 33% better margin for the relevance floor to sit in. Asymmetric by design:
# documents and queries get different prefixes.
_DOC_PREFIX = "search_document: "
_QUERY_PREFIX = "search_query: "


def ingest() -> int:
    """(Re)build the index from corpus/*.md. Returns the chunk count."""
    files = sorted(CORPUS_DIR.glob("*.md"))
    if not files:
        raise RuntimeError(f"No .md files in {CORPUS_DIR}")

    staged = []
    for f in files:
        text = f.read_text()
        m = re.search(r"^#\s+(.+)$", text, re.M)
        title = m.group(1).strip() if m else f.stem
        authority = SOURCE_AUTHORITY.get(f.name, DEFAULT_AUTHORITY)
        for piece in _split_markdown(text):
            h = re.search(r"^#{2,3}\s+(.+)$", piece, re.M)
            staged.append({
                "doc": f.name, "title": title,
                "section": h.group(1).strip() if h else "",
                "text": piece, "authority": authority,
            })

    vectors = embed([f"{_DOC_PREFIX}{c['title']}\n{c['text']}" for c in staged])

    with session() as s:
        s.execute(delete(Chunk))
        s.add_all([Chunk(**c, embedding=v) for c, v in zip(staged, vectors)])
        s.commit()
    return len(staged)


def search(query: str, k: int = TOP_K) -> list[dict]:
    """Top-k chunks by cosine similarity. Hits carry a stable S-id for citation."""
    qv = embed([_QUERY_PREFIX + query])[0]
    with session() as s:
        rows = s.execute(
            select(Chunk, Chunk.embedding.cosine_distance(qv).label("dist"))
            .order_by("dist")
            .limit(k)
        ).all()

    hits = []
    for i, (chunk, dist) in enumerate(rows, start=1):
        hits.append({
            "id": f"S{i}",                  # citation handle, stable within one answer
            "chunk_id": chunk.id,
            "doc": chunk.doc,
            "title": chunk.title,
            "section": chunk.section,
            "text": chunk.text,
            "authority": chunk.authority,
            "similarity": 1.0 - float(dist),  # pgvector gives distance; we want sim
        })
    return hits


def is_out_of_scope(hits: list[dict]) -> bool:
    """True when nothing in the governed corpus is relevant.

    This is what makes an out-of-scope question score zero instead of being
    confidently invented. The prototype's mockup answered "find me a real estate
    agent" with 87% confidence and three fabricated sources; that is the failure
    this check exists to prevent.
    """
    return not hits or hits[0]["similarity"] < RELEVANCE_FLOOR
