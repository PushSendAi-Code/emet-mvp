"""The router. Resolves an assistant name to a real (provider, model_id) and calls it.

The catalogue below is the enterprise's allow-list: which assistants IT permits.
It is deliberately real — every entry is a distinct model on a distinct provider,
so "model-agnostic" is something the system does rather than something the deck
claims.
"""
from .base import ChatResult, Provider, ProviderError, RateLimited
from .gemini import GeminiProvider
from .nvidia import NvidiaProvider
from .ollama import OllamaProvider
from .openai import OpenAIProvider

_PROVIDERS: dict[str, Provider] = {
    "nvidia": NvidiaProvider(),
    "gemini": GeminiProvider(),
    "ollama": OllamaProvider(),
    "openai": OpenAIProvider(),
}

# name -> (provider, model_id, vendor)
CATALOGUE = {
    "ChatGPT (GPT-4o)": ("openai", "gpt-4o", "OpenAI"),
    "Llama 3.1 70B":   ("nvidia", "meta/llama-3.1-70b-instruct", "Meta"),
    "Llama 3.1 8B":    ("nvidia", "meta/llama-3.1-8b-instruct", "Meta"),
    "GPT-OSS 120B":    ("nvidia", "openai/gpt-oss-120b", "OpenAI"),
    # Note the alias. We request "gemini-flash-lite-latest"; Google resolves it and
    # reports running "gemini-3.1-flash-lite". requested != attested, so this row
    # lands in the log with attested=False — not an error, but exactly the kind of
    # silent version drift FINRA means by "tracking which model version was used
    # and when". A system that logged only the requested name would never see it.
    "Gemini Flash Lite": ("gemini", "gemini-flash-lite-latest", "Google"),
    "Qwen 2.5 (private)": ("ollama", "qwen2.5:7b", "Self-hosted"),
    # Grok is in the catalogue precisely so it can be REFUSED. IT Security Standard
    # 3.1.3 — one of the governed documents in this corpus — prohibits it: "no
    # executed DPA and no enterprise data-handling commitment." The policy engine
    # enforcing what the bank's own policy says is the entire idea.
    #
    # There is no xAI key configured, and there does not need to be: the request is
    # refused in-process, before any call is constructed. That is what "blocked at
    # the gateway" has to mean. A block that happens after the prompt has reached
    # the vendor has protected nobody.
    "Grok (xAI)": ("xai", "grok-2", "xAI"),
}


def get(provider_name: str) -> Provider:
    try:
        return _PROVIDERS[provider_name]
    except KeyError:
        raise ProviderError(f"unknown provider: {provider_name!r}") from None


def resolve(assistant: str):
    """assistant name -> (provider_name, model_id, vendor). Raises if unknown."""
    try:
        return CATALOGUE[assistant]
    except KeyError:
        raise ProviderError(f"unknown assistant: {assistant!r}") from None


def chat(assistant: str, messages, **kw) -> ChatResult:
    """Route to whichever provider actually serves this assistant.

    Note what this does NOT do: fall back to another model on failure. A silent
    substitution would put a model in the audit log that the policy never
    approved. If the chosen model is unavailable, that is an honest error, and
    the gateway logs it as one.
    """
    provider_name, model_id, _ = resolve(assistant)
    return get(provider_name).chat(messages, model_id, **kw)


def embed(texts, **kw) -> list[list[float]]:
    """Embeddings always run locally. See providers/ollama.py."""
    return get("ollama").embed(texts, **kw)


__all__ = ["CATALOGUE", "ChatResult", "ProviderError", "RateLimited",
           "chat", "embed", "get", "resolve"]
