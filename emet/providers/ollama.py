"""Ollama. Local, free, no rate limit.

Two jobs:
  1. A self-hosted chat model — the "private model" case an enterprise will
     insist on for restricted data that must never leave the building.
  2. ALL embeddings. The prototype embedded via the NVIDIA free tier and 429'd
     with two concurrent users; embeddings are the highest-volume call in the
     system and have no business depending on someone else's quota.
"""
import httpx

from ..config import EMBED_MODEL, OLLAMA_HOST
from .base import ChatResult, Provider, ProviderError


class OllamaProvider(Provider):
    name = "ollama"

    def chat(self, messages, model, *, temperature=0.0, max_tokens=900,
             json_mode=False) -> ChatResult:
        body = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": temperature, "num_predict": max_tokens},
        }
        if json_mode:
            body["format"] = "json"
        try:
            with httpx.Client(timeout=300) as c:  # local models are slow, not flaky
                r = c.post(f"{OLLAMA_HOST}/api/chat", json=body)
                r.raise_for_status()
                data = r.json()
        except httpx.HTTPError as e:
            raise ProviderError(f"Ollama unreachable at {OLLAMA_HOST}: {e}",
                                provider=self.name) from e
        return ChatResult(
            text=data.get("message", {}).get("content", ""),
            model_id=data.get("model") or "",
            provider=self.name,
            requested_model=model,
            prompt_tokens=data.get("prompt_eval_count", 0),
            completion_tokens=data.get("eval_count", 0),
        )

    def embed(self, texts, *, model=None) -> list[list[float]]:
        model = model or EMBED_MODEL
        vectors = []
        for i in range(0, len(texts), 32):
            batch = texts[i:i + 32]
            try:
                with httpx.Client(timeout=300) as c:
                    r = c.post(f"{OLLAMA_HOST}/api/embed",
                               json={"model": model, "input": batch})
                    r.raise_for_status()
                    data = r.json()
            except httpx.HTTPError as e:
                raise ProviderError(
                    f"Ollama embed failed ({model}) at {OLLAMA_HOST}: {e}",
                    provider=self.name,
                ) from e
            vectors.extend(data["embeddings"])
        return vectors
