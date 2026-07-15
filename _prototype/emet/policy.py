"""The policy & compliance gateway: allowed models, thresholds, PII redaction, audit log."""
import re
from datetime import datetime

# Governance state the admin console writes to and /ask reads from.
# Real, distinct models served by NVIDIA NIM. Names are honest: the MVP proves
# model-agnostic governance, so nothing here is relabelled as a model it isn't.
STATE = {
    "assistants": [
        {"name": "Llama 3.1 70B", "vendor": "Meta", "model": "meta/llama-3.1-70b-instruct", "allowed": True},
        {"name": "GPT-OSS 120B", "vendor": "OpenAI", "model": "openai/gpt-oss-120b", "allowed": True},
        {"name": "Qwen3-Next 80B", "vendor": "Alibaba", "model": "qwen/qwen3-next-80b-a3b-instruct", "allowed": True},
        {"name": "Nemotron 70B", "vendor": "NVIDIA (private)", "model": "nvidia/llama-3.1-nemotron-70b-instruct", "allowed": True},
        {"name": "DeepSeek V4", "vendor": "DeepSeek", "model": "deepseek-ai/deepseek-v4-pro", "allowed": False},
    ],
    "min_truth_score": 80,
    "require_citations": True,
    "redact_pii": True,
}

AUDIT = []

# Deliberately conservative patterns — a real deployment would use a proper NER/DLP engine.
_PII = [
    (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[SSN_REDACTED]"),
    (re.compile(r"\b(?:\d[ -]?){13,16}\b"), "[CARD_REDACTED]"),
    (re.compile(r"\b[\w.%+-]+@[\w.-]+\.[A-Za-z]{2,}\b"), "[EMAIL_REDACTED]"),
    (re.compile(r"\b(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]\d{3}[-.\s]\d{4}\b"), "[PHONE_REDACTED]"),
    (re.compile(r"\b(?:acct|account)[#\s:]*\d{6,}\b", re.I), "[ACCOUNT_REDACTED]"),
]


def redact(text: str):
    """Strip PII before anything leaves the bank. Returns (clean_text, what_was_hit)."""
    hits = []
    clean = text
    for pattern, label in _PII:
        clean, n = pattern.subn(label, clean)
        if n:
            hits.append(label.strip("[]").replace("_REDACTED", "").title())
    return clean, hits


def active_model(requested: str | None = None):
    """Resolve which model to call, enforcing the allow-list. Returns (name, model_id)."""
    allowed = [a for a in STATE["assistants"] if a["allowed"]]
    if not allowed:
        return None, None
    if requested:
        for a in allowed:
            if a["name"] == requested:
                return a["name"], a["model"]
        return None, None  # requested a blocked assistant
    return allowed[0]["name"], allowed[0]["model"]


def log(entry: dict):
    AUDIT.insert(0, {"ts": datetime.now().strftime("%H:%M:%S"), **entry})
    del AUDIT[50:]
