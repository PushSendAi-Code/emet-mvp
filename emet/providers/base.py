"""Provider interface.

The one rule this module exists to enforce:

    ChatResult.model_id is the model the PROVIDER SAYS IT RAN.

Never the label the caller asked for. The prototype conflated the two — the UI
let you pick "GPT-OSS 120B", the code silently generated on Llama 70B anyway,
and the audit log recorded the model that never ran. For a product whose entire
value is a defensible attestation, a false model attribution in the evidence is
worse than no evidence at all. Everything downstream reads `model_id` and the
provider is the only thing allowed to set it.
"""
from dataclasses import dataclass, field


class ProviderError(Exception):
    """Upstream failed. Carries enough to log honestly."""

    def __init__(self, message, *, provider="", status=None, retryable=False):
        super().__init__(message)
        self.provider = provider
        self.status = status
        self.retryable = retryable


class RateLimited(ProviderError):
    """Upstream pushed back. Surfaced to the caller, never a 500."""

    def __init__(self, message, *, provider=""):
        super().__init__(message, provider=provider, status=429, retryable=True)


@dataclass
class ChatResult:
    text: str
    model_id: str          # what the provider reported running. The attestation.
    provider: str
    requested_model: str    # what we asked for; may differ, and if it does we log both
    prompt_tokens: int = 0
    completion_tokens: int = 0
    raw: dict = field(default_factory=dict)

    @property
    def attested(self) -> bool:
        """Did we get back the model we asked for?

        A mismatch is not necessarily an error (providers alias and version
        their names), but it is always worth recording — silently substituting
        a model is exactly the failure this system exists to catch in others.
        """
        return bool(self.model_id) and self.model_id == self.requested_model


class Provider:
    name = "base"

    def chat(self, messages, model, *, temperature=0.0, max_tokens=900,
             json_mode=False) -> ChatResult:
        raise NotImplementedError

    def embed(self, texts, *, model=None) -> list[list[float]]:
        raise NotImplementedError
