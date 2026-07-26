"""Configuration. One place, no magic."""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# development | production. In production, the app refuses to boot on dev-default
# secrets (see require_safe_secrets, called at startup). Keeping this explicit means
# a forgotten override fails loud in the deploy, never silent in front of a customer.
ENV = os.getenv("EMET_ENV", "development").lower()
IS_PROD = ENV == "production"

CORPUS_DIR = ROOT / "corpus"

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg://emet:emet@localhost:5433/emet"
)

# Browsers allowed to call the API (the console + the extension). Wide-open only in
# development; a real deployment sets EMET_CORS_ORIGINS to a comma-separated allow-list.
_cors = os.getenv("EMET_CORS_ORIGINS", "").strip()
CORS_ORIGINS = [o.strip() for o in _cors.split(",") if o.strip()] or ["*"]

# --- Providers -------------------------------------------------------------
# Model-agnosticism is pillar zero, so a "model" is always (provider, model_id).
# Nothing downstream is allowed to assume a single vendor.

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"

# OpenAI proper — so "govern my ChatGPT" is literally true at the API level. An
# internal app that calls gpt-4o repoints its base_url at Emet and is governed.
# (The consumer chatgpt.com web app cannot be governed this way — that needs a
# browser extension, which is deferred. The gateway governs API traffic.)
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")

OLLAMA_HOST = os.getenv("OLLAMA_HOST", "http://localhost:11434")

# --- Identity & access (MVP) ----------------------------------------------
# Simple, self-contained auth: stdlib JWT (HS256) + pbkdf2 password hashing, no
# external IdP. The AuthProvider interface (emet/auth/provider.py) is the seam
# that lets Keycloak/WorkOS/Auth0 drop in later without touching authz or the
# pipeline. See ADR-001.
#
# In production this secret MUST come from the environment. The dev fallback is
# deliberately obvious so a forgotten override fails loud in review, not silent.
JWT_SECRET = os.getenv("EMET_JWT_SECRET", "dev-only-change-me-in-production")
JWT_ALGO = "HS256"
ACCESS_TTL_MIN = int(os.getenv("EMET_ACCESS_TTL_MIN", "60"))       # short-lived
REFRESH_TTL_MIN = int(os.getenv("EMET_REFRESH_TTL_MIN", str(60 * 24 * 7)))  # 7d
AUTH_PROVIDER = os.getenv("EMET_AUTH_PROVIDER", "local")           # local | oidc(future)

# Bootstrap admin, created on first boot if the users table is empty. Change the
# password immediately in any real deployment.
SEED_ADMIN_EMAIL = os.getenv("EMET_ADMIN_EMAIL", "admin@acme.com")
SEED_ADMIN_PASSWORD = os.getenv("EMET_ADMIN_PASSWORD", "admin")

# Embeddings run on Ollama: local, free, and immune to the free-tier 429s that
# made the prototype unusable with two concurrent users.
EMBED_MODEL = os.getenv("OLLAMA_EMBED_MODEL", "nomic-embed-text")
EMBED_DIM = 768  # nomic-embed-text

# The verifier. The only original IP in the system, and now the only component
# with a measured number behind it (eval_verifier.py).
#
# MEASURED on the hard suite — plausible-absent, subtle-shift, overreach, paraphrase:
#
#   verifier            precision   recall   FALSE-ALARM RATE
#   Llama 3.1 8B            80%       80%          33%   <- rejected
#   Llama 3.1 70B           88%       70%          17%   <- rejected
#   Gemini Flash Lite      100%       60%           0%
#   GPT-OSS 120B           100%       70%           0%   <- chosen
#
# The 8B was doing LEXICAL matching, not entailment: it flagged "an outside vendor
# may not keep our data longer than a month" as a hallucination, when the policy
# says exactly that in different words. Telling a compliance officer their own true
# policy is a fabrication, one time in three, would end the pilot.
#
# We deliberately trade recall for precision. A missed lie is caught by the human
# reviewer downstream; a FALSE ACCUSATION destroys trust permanently and cannot be
# walked back. Hence: "flags for human review", never "guarantees truth".
VERIFIER_PROVIDER = os.getenv("VERIFIER_PROVIDER", "nvidia")
VERIFIER_MODEL = os.getenv("VERIFIER_MODEL", "openai/gpt-oss-120b")

# The request governor — runs BEFORE the prompt is sent to an external assistant, to
# classify sensitivity by MEANING (which Presidio's NER cannot). A small, fast Llama
# on NVIDIA: this is a per-request pre-flight, so speed matters (8B ≈ 1.3s).
GOVERNOR_PROVIDER = os.getenv("GOVERNOR_PROVIDER", "nvidia")
GOVERNOR_MODEL = os.getenv("GOVERNOR_MODEL", "meta/llama-3.1-8b-instruct")

# --- Retrieval -------------------------------------------------------------
TOP_K = int(os.getenv("TOP_K", "5"))

# Below this cosine similarity the corpus has nothing to say, and an honest
# "no approved source covers this" beats a confident invention.
#
# CALIBRATED, NOT GUESSED — and re-calibrated for nomic-embed-text, whose vector
# space is nothing like the prototype's embedder (the old 0.32 would have let
# "find me a real estate agent" through at 0.52 and answered it).
#
# Measured on this corpus, with the nomic task prefixes:
#     answerable questions   bottom out at  0.662
#     out-of-corpus questions top out at    0.569
# 0.60 sits in that gap, biased slightly toward answering — because a false
# refusal is as damaging as a hallucination, and the prototype learned that the
# hard way when a 0.45 floor started refusing "Can I use Grok?".
#
# RE-CALIBRATE whenever the corpus or the embedding model changes. This number is
# a property of the pair, not a constant. Run: python -m emet.calibrate
RELEVANCE_FLOOR = float(os.getenv("RELEVANCE_FLOOR", "0.60"))

# How authoritative each source is. Feeds the source-reliability signal.
# --- Production safety gate -----------------------------------------------
# Called once at startup (app.py). In production, dev-default secrets are a
# deploy mistake, not a convenience — so we refuse to boot rather than run a
# customer's audit trail behind a signing key that is printed in this file.
_DEV_DEFAULT_JWT = "dev-only-change-me-in-production"
_DEV_DEFAULT_ADMIN_PW = "admin"


def require_safe_secrets() -> None:
    if not IS_PROD:
        return
    problems = []
    if JWT_SECRET == _DEV_DEFAULT_JWT or len(JWT_SECRET) < 32:
        problems.append(
            "EMET_JWT_SECRET is unset, default, or too short (need >=32 random chars)")
    if SEED_ADMIN_PASSWORD == _DEV_DEFAULT_ADMIN_PW:
        problems.append("EMET_ADMIN_PASSWORD is still the default 'admin'")
    if problems:
        raise RuntimeError(
            "Refusing to start in production with unsafe secrets:\n  - "
            + "\n  - ".join(problems)
            + "\nSet these in the environment and redeploy.")


SOURCE_AUTHORITY = {
    "data-privacy-policy-v6.md": 1.0,
    "it-security-standard-3.1.md": 1.0,
    "bsa-aml-policy-v12.md": 1.0,
    "ai-acceptable-use-policy.md": 0.95,
    "commercial-lending-kyc-sop.md": 0.95,
    "master-vendor-agreement-template.md": 0.95,
    "legal-playbook.md": 0.9,
    "procurement-policy-v3.md": 0.9,
    "vendor-dpa-northwind.md": 0.85,
}
DEFAULT_AUTHORITY = 0.7
