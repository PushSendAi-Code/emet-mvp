"""OpenAI. The real one — so "govern my ChatGPT" is literally true at the API level.

Any internal app that calls gpt-4o changes its base_url to Emet and every call is
governed, redacted, verified, and logged. What this does NOT do is govern the
consumer chatgpt.com web app — that traffic never touches this gateway, and
catching it needs a browser extension (deferred). Be honest about which ChatGPT
this covers: the API, not the website.
"""
import time

import httpx

from ..config import OPENAI_API_KEY, OPENAI_BASE_URL
from .base import ChatResult, Provider, ProviderError, RateLimited


class OpenAIProvider(Provider):
    name = "openai"

    def chat(self, messages, model, *, temperature=0.0, max_tokens=900,
             json_mode=False) -> ChatResult:
        if not OPENAI_API_KEY:
            raise ProviderError(
                "OPENAI_API_KEY is not set. Add it to .env to govern OpenAI models.",
                provider=self.name,
            )
        headers = {"Authorization": f"Bearer {OPENAI_API_KEY}",
                   "Content-Type": "application/json"}
        body = {"model": model, "messages": messages,
                "temperature": temperature, "max_tokens": max_tokens}
        if json_mode:
            body["response_format"] = {"type": "json_object"}

        delay, last = 2.0, None
        for i in range(3):
            with httpx.Client(timeout=120) as c:
                r = c.post(f"{OPENAI_BASE_URL}/chat/completions",
                           headers=headers, json=body)
            if r.status_code < 400:
                data = r.json()
                usage = data.get("usage") or {}
                return ChatResult(
                    text=data["choices"][0]["message"]["content"],
                    model_id=data.get("model") or "",  # OpenAI resolves aliases here
                    provider=self.name,
                    requested_model=model,
                    prompt_tokens=usage.get("prompt_tokens", 0),
                    completion_tokens=usage.get("completion_tokens", 0),
                )
            last = r
            if (r.status_code == 429 or r.status_code >= 500) and i < 2:
                time.sleep(delay)
                delay *= 2
                continue
            break
        if last.status_code == 429:
            raise RateLimited("OpenAI rate limit reached.", provider=self.name)
        raise ProviderError(f"OpenAI {last.status_code}: {last.text[:200]}",
                            provider=self.name, status=last.status_code)
