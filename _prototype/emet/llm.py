"""NVIDIA NIM client: chat + embeddings."""
import json
import time

import httpx

from .config import (CHAT_MODEL, EMBED_MODEL, NVIDIA_API_KEY, NVIDIA_BASE_URL,
                     VERIFIER_MODEL)

_HEADERS = {
    "Authorization": f"Bearer {NVIDIA_API_KEY}",
    "Content-Type": "application/json",
}


class RateLimited(Exception):
    """NVIDIA's free tier pushed back. Surfaced to the user, never a 500."""


def _post_with_retry(url, body, attempts=4):
    """NVIDIA's free tier 429s under concurrent load. Back off rather than fail the request."""
    delay = 2.0
    last = None
    for i in range(attempts):
        with httpx.Client(timeout=120) as c:
            r = c.post(url, headers=_HEADERS, json=body)
        if r.status_code < 400:
            return r.json()
        last = r
        if r.status_code == 429 or r.status_code >= 500:
            if i < attempts - 1:
                time.sleep(delay)
                delay *= 2
                continue
        break
    if last is not None and last.status_code == 429:
        raise RateLimited("NVIDIA free-tier rate limit reached. Wait a moment and retry.")
    last.raise_for_status()


def chat(messages, model=None, temperature=0.2, max_tokens=900, json_mode=False):
    """One chat completion against NVIDIA NIM."""
    body = {
        "model": model or CHAT_MODEL,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    if json_mode:
        body["response_format"] = {"type": "json_object"}
    return _post_with_retry(f"{NVIDIA_BASE_URL}/chat/completions", body)["choices"][0]["message"]["content"]


def chat_json(messages, model=None, max_tokens=2400):
    """Chat completion constrained to a JSON object via NIM structured output."""
    raw = chat(messages, model=model or VERIFIER_MODEL, temperature=0.0,
               max_tokens=max_tokens, json_mode=True)
    return _extract_json(raw)


def _extract_json(raw: str):
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("```")[1]
        if text.startswith("json"):
            text = text[4:]
        text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        try:
            return json.loads(text[start:end + 1])
        except json.JSONDecodeError:
            pass

    # Salvage a truncated array: recover every complete {...} object we did receive.
    # Without this, one over-long response silently becomes "no claims" -> score 0, which
    # reads as a hallucination gate firing when it is really just a parse failure.
    objs, depth, buf = [], 0, ""
    for ch in text[text.find("[") + 1:] if "[" in text else "":
        if ch == "{":
            depth += 1
        if depth:
            buf += ch
        if ch == "}":
            depth -= 1
            if depth == 0:
                try:
                    objs.append(json.loads(buf))
                except json.JSONDecodeError:
                    pass
                buf = ""
    if objs:
        key = "verdicts" if "verdict" in objs[0] else "claims"
        return {key: objs}
    raise ValueError(f"could not parse JSON from model output: {text[:120]!r}")


def embed(texts, input_type="passage"):
    """Embed a list of strings. input_type must be 'query' or 'passage' for e5 models."""
    vectors = []
    for i in range(0, len(texts), 32):
        batch = texts[i:i + 32]
        body = {
            "model": EMBED_MODEL,
            "input": batch,
            "input_type": input_type,
            "encoding_format": "float",
            "truncate": "END",
        }
        payload = _post_with_retry(f"{NVIDIA_BASE_URL}/embeddings", body)
        data = sorted(payload["data"], key=lambda d: d["index"])
        vectors.extend(d["embedding"] for d in data)
    return vectors
