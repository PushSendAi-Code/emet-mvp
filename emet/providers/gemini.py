"""Google Gemini. Native REST — not OpenAI-shaped, which is the point:
a real second vendor proves the router actually routes.
"""
import time

import httpx

from ..config import GEMINI_API_KEY, GEMINI_BASE_URL
from .base import ChatResult, Provider, ProviderError, RateLimited


class GeminiProvider(Provider):
    name = "gemini"

    def chat(self, messages, model, *, temperature=0.0, max_tokens=900,
             json_mode=False) -> ChatResult:
        # Gemini splits the system prompt out and calls the assistant "model".
        system = "\n\n".join(m["content"] for m in messages if m["role"] == "system")
        contents = [
            {"role": "model" if m["role"] == "assistant" else "user",
             "parts": [{"text": m["content"]}]}
            for m in messages if m["role"] != "system"
        ]
        body = {
            "contents": contents,
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max_tokens,
            },
        }
        if system:
            body["systemInstruction"] = {"parts": [{"text": system}]}
        if json_mode:
            body["generationConfig"]["responseMimeType"] = "application/json"

        url = f"{GEMINI_BASE_URL}/models/{model}:generateContent"
        data, last, delay = None, None, 2.0
        for i in range(3):
            with httpx.Client(timeout=120) as c:
                r = c.post(url, params={"key": GEMINI_API_KEY}, json=body)
            if r.status_code < 400:
                data = r.json()
                break
            last = r
            if (r.status_code in (429, 503) or r.status_code >= 500) and i < 2:
                time.sleep(delay)
                delay *= 2
                continue
            break

        if data is None:
            if last is not None and last.status_code == 429:
                raise RateLimited("Gemini rate limit reached.", provider=self.name)
            raise ProviderError(f"Gemini {last.status_code}: {last.text[:200]}",
                                provider=self.name, status=last.status_code)

        candidates = data.get("candidates") or []
        if not candidates:
            # Usually a safety block. Say so plainly rather than returning "".
            raise ProviderError(
                f"Gemini returned no candidates: {data.get('promptFeedback', {})}",
                provider=self.name,
            )
        parts = candidates[0].get("content", {}).get("parts") or [{}]
        usage = data.get("usageMetadata") or {}
        return ChatResult(
            text="".join(p.get("text", "") for p in parts),
            # Gemini reports the resolved version here (e.g. "gemini-2.0-flash-001"
            # for a request to "gemini-2.0-flash"). That resolution is exactly what
            # the audit log needs to record.
            model_id=data.get("modelVersion") or "",
            provider=self.name,
            requested_model=model,
            prompt_tokens=usage.get("promptTokenCount", 0),
            completion_tokens=usage.get("candidatesTokenCount", 0),
        )
