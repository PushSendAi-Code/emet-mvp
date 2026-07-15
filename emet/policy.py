"""The policy control plane: which assistants IT allows, and the rules of the road.

Kept deliberately thin. Policy is not the moat — Purview, Zscaler, Netskope and
WitnessAI all do this, and Microsoft now ships it inside a licence the customer
already owns. What matters here is not that we can block; it is that every
decision is written to the evidence log.

    A block that isn't logged is a feature. A block that is logged is a control.
"""
from dataclasses import dataclass

from .providers import CATALOGUE


@dataclass
class Decision:
    allowed: bool
    reason: str = ""
    assistant: str = ""


# In-memory for the MVP; this is admin state, and it moves to Postgres the moment
# a second person touches the console.
STATE = {
    # assistant name -> allowed
    "assistants": {name: True for name in CATALOGUE},
    # Measured, not assumed. On the same NVIDIA tier and the same prompt:
    #   Llama 3.1 70B     56.0s   <- heavily contended; unusable
    #   GPT-OSS 120B       6.2s
    #   Gemini Flash Lite  1.9s   <- default
    #   Llama 3.1 8B       1.3s
    # This is exactly what model-agnosticism is FOR: a 30x latency problem is a
    # config change, not a re-architecture. Re-measure per deployment.
    "default_assistant": "Gemini Flash Lite",
    "min_truth_score": 0,      # 0 = do not block on score. Raise it per deployment.
    "require_citations": False,
    "redact_pii": True,
}

# Blocked out of the box — and not arbitrarily. IT Security Standard 3.1.3, which
# is sitting in this corpus, prohibits Grok by name. The gateway is enforcing the
# bank's own written policy, which is the only kind of enforcement a CCO believes.
STATE["assistants"]["Grok (xAI)"] = False


def assistants() -> list[dict]:
    out = []
    for name, (provider, model_id, vendor) in CATALOGUE.items():
        out.append({
            "name": name,
            "vendor": vendor,
            "provider": provider,
            "model": model_id,
            "allowed": STATE["assistants"].get(name, False),
        })
    return out


def default_assistant() -> str | None:
    preferred = STATE.get("default_assistant")
    if preferred and STATE["assistants"].get(preferred):
        return preferred
    # The configured default was revoked by an admin. Fall through to any allowed
    # assistant rather than failing — but never to a blocked one.
    for name, allowed in STATE["assistants"].items():
        if allowed:
            return name
    return None


def check(assistant: str | None) -> Decision:
    """Resolve and authorise an assistant BEFORE any model is called.

    The refusal happens here, in-process, with no request leaving the building —
    which is the whole point. An allow-list that blocks after the prompt has
    already reached the vendor has protected nobody.
    """
    if not assistant:
        name = default_assistant()
        if not name:
            return Decision(False, "No assistant is approved for use.")
        return Decision(True, assistant=name)

    if assistant not in CATALOGUE:
        return Decision(False, f"'{assistant}' is not a known assistant.")
    if not STATE["assistants"].get(assistant, False):
        return Decision(
            False,
            f"'{assistant}' is not approved by IT. Request refused before any "
            f"data left the building.",
            assistant=assistant,
        )
    return Decision(True, assistant=assistant)


def set_allowed(assistant: str, allowed: bool) -> None:
    if assistant in CATALOGUE:
        STATE["assistants"][assistant] = allowed
