"""The universe of grantable capabilities.

The admin UI reads these to build its checkboxes; the resolver uses them as the
top-of-chain default (an org with no policy can use everything). Keeping the lists
in one place means "what can be granted" and "what is granted" never drift.
"""
from ..config import SOURCE_AUTHORITY
from ..providers import CATALOGUE

# Models = the provider catalogue's assistant names.
ALL_MODELS: list[str] = list(CATALOGUE.keys())

# "MCP tools" — the codebase has no MCP yet (external answers come via browser
# automation), so the tool catalogue is the governed *capabilities* that behave
# like tools. Modelled generically so real MCP tools slot in unchanged.
ALL_TOOLS: list[str] = [
    "web:ChatGPT",       # drive the user's ChatGPT web session
    "web:Claude",        # drive the user's Claude web session
    "retrieval",         # RAG over the approved corpus
]

# RAG sources = the approved corpus documents.
ALL_SOURCES: list[str] = list(SOURCE_AUTHORITY.keys())

# Feature permissions — coarse capability flags enforced at the route layer.
ALL_FEATURES: list[str] = [
    "chat",              # the governed chat surface
    "ask",               # the governed ask surface
    "web_automation",    # ask-via-web (browser-driven ChatGPT/Claude)
    "verify_external",   # extension: verify an answer Emet did not generate
    "export_evidence",   # download the audit CSV
    "view_metrics",      # see the confabulation-rate dashboard
]
