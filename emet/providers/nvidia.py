"""NVIDIA NIM. OpenAI-compatible."""
import time

import httpx

from ..config import NVIDIA_API_KEY, NVIDIA_BASE_URL
from .base import ChatResult, Provider, ProviderError, RateLimited


class NvidiaProvider(Provider):
    name = "nvidia"

    def _post(self, path, body, attempts=3):
        headers = {"Authorization": f"Bearer {NVIDIA_API_KEY}",
                   "Content-Type": "application/json"}
        delay, last = 2.0, None
        for i in range(attempts):
            with httpx.Client(timeout=120) as c:
                r = c.post(f"{NVIDIA_BASE_URL}{path}", headers=headers, json=body)
            if r.status_code < 400:
                return r.json()
            last = r
            if r.status_code == 429 or r.status_code >= 500:
                if i < attempts - 1:
                    time.sleep(delay)
                    delay *= 2
                    continue
            break
        if last.status_code == 429:
            raise RateLimited(
                "NVIDIA rate limit reached. This is an upstream capacity limit, "
                "not a verification failure.",
                provider=self.name,
            )
        raise ProviderError(f"NVIDIA {last.status_code}: {last.text[:200]}",
                            provider=self.name, status=last.status_code)

    def chat(self, messages, model, *, temperature=0.0, max_tokens=900,
             json_mode=False) -> ChatResult:
        body = {"model": model, "messages": messages,
                "temperature": temperature, "max_tokens": max_tokens}
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        data = self._post("/chat/completions", body)
        usage = data.get("usage") or {}
        return ChatResult(
            text=data["choices"][0]["message"]["content"],
            # The provider's own claim about what ran. This is the attestation.
            model_id=data.get("model") or "",
            provider=self.name,
            requested_model=model,
            prompt_tokens=usage.get("prompt_tokens", 0),
            completion_tokens=usage.get("completion_tokens", 0),
        )
