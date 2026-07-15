import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.getenv("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
CHAT_MODEL = os.getenv("NVIDIA_CHAT_MODEL", "meta/llama-3.1-70b-instruct")
EMBED_MODEL = os.getenv("NVIDIA_EMBED_MODEL", "nvidia/nv-embedqa-e5-v5")
# Verification is a checking task, not a generation task — a small model does it well and
# fast. Running it on the 70B cost ~52s of a ~62s request.
VERIFIER_MODEL = os.getenv("NVIDIA_VERIFIER_MODEL", "meta/llama-3.1-8b-instruct")

CORPUS_DIR = ROOT / "corpus"
INDEX_CACHE = ROOT / ".index_cache.json"

# Retrieval
TOP_K = 5
# Below this cosine similarity, the corpus has nothing relevant to say. This is what makes
# an out-of-scope question score near zero instead of being confidently answered.
#
# Calibrated against the corpus, not guessed. Genuinely answerable questions bottom out
# around 0.37 ("Is Grok approved?" = 0.366); genuinely out-of-corpus ones top out around
# 0.27 (real estate = 0.274, weather = 0.192). 0.32 sits in the gap with margin on both
# sides. Re-check this if the corpus changes materially.
RELEVANCE_FLOOR = 0.32

# How authoritative each source is. Feeds the "source reliability" signal.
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
