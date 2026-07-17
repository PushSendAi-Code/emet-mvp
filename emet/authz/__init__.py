"""Authorization plane — the deterministic access-control front gate.

This is the Postgres home the README promised for `policy.STATE`: "Governance
state is in-memory; it moves to Postgres the moment a second admin touches it."

Not to be confused with the LLM governor (emet/governor.py), which classifies a
prompt by *meaning* on the web path. This engine is deterministic, policy-driven,
and runs on every request: it decides which models, tools, and sources a principal
may use, and enforces daily limits — resolved along Org -> Dept -> Team -> User.
See ADR-002.
"""
from .engine import Decision, authorize
from .resolver import EffectivePolicy, resolve_effective_policy

__all__ = ["Decision", "EffectivePolicy", "authorize", "resolve_effective_policy"]
