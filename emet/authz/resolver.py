"""Effective-policy resolution: Org -> Dept -> Team -> User.

The one invariant, and the reason this is safe to expose to admins at four levels:

    A child can only ever NARROW what its parent granted. Never widen.

- Allow-lists (models / tools / sources): each level that sets a list intersects it
  with the running set. A team cannot grant a model the org withheld.
- Numeric limits (daily tokens / requests): the tightest (minimum) value along the
  chain wins. A team cannot raise a cap the org set.
- Features: enabled only if no level in the chain disables it (AND semantics).

"Lower-level overrides where appropriate" therefore means *tighten*, which is the
only override direction that cannot be used to privilege-escalate. Raising a limit
for a team is done by widening it at the org (or by an explicit grant model, a
documented future extension) — never by a child silently exceeding its parent.

Deterministic and pure: same inputs, same output, no model call.
"""
from dataclasses import dataclass, field

from sqlalchemy import select

from ..db import session
from . import catalogue
from .models import Policy


@dataclass
class EffectivePolicy:
    models: set[str] = field(default_factory=lambda: set(catalogue.ALL_MODELS))
    tools: set[str] = field(default_factory=lambda: set(catalogue.ALL_TOOLS))
    sources: set[str] = field(default_factory=lambda: set(catalogue.ALL_SOURCES))
    daily_token_limit: int | None = None       # None = unlimited
    daily_request_limit: int | None = None
    features: set[str] = field(default_factory=lambda: set(catalogue.ALL_FEATURES))
    trail: list[str] = field(default_factory=list)  # which scopes contributed

    def as_dict(self) -> dict:
        return {
            "models": sorted(self.models),
            "tools": sorted(self.tools),
            "sources": sorted(self.sources),
            "daily_token_limit": self.daily_token_limit,
            "daily_request_limit": self.daily_request_limit,
            "features": sorted(self.features),
            "resolved_from": self.trail,
        }


def _apply(eff: EffectivePolicy, p: Policy) -> None:
    if p.models_allow is not None:
        eff.models &= set(p.models_allow)
    if p.tools_allow is not None:
        eff.tools &= set(p.tools_allow)
    if p.sources_allow is not None:
        eff.sources &= set(p.sources_allow)

    if p.daily_token_limit is not None:
        eff.daily_token_limit = (p.daily_token_limit if eff.daily_token_limit is None
                                 else min(eff.daily_token_limit, p.daily_token_limit))
    if p.daily_request_limit is not None:
        eff.daily_request_limit = (p.daily_request_limit if eff.daily_request_limit is None
                                   else min(eff.daily_request_limit, p.daily_request_limit))

    for name, enabled in (p.features or {}).items():
        if not enabled:
            eff.features.discard(name)
    eff.trail.append(f"{p.scope_type}:{p.scope_id}")


def resolve_effective_policy(principal) -> EffectivePolicy:
    """Walk the principal's chain top-down and fold each policy in."""
    chain = [("org", principal.org_id), ("dept", principal.dept_id),
             ("team", principal.team_id), ("user", principal.user_id)]
    chain = [(t, i) for t, i in chain if i is not None]

    eff = EffectivePolicy()
    if not chain:
        return eff

    with session() as s:
        rows = {
            (p.scope_type, p.scope_id): p
            for p in s.execute(
                select(Policy).where(
                    Policy.scope_type.in_([t for t, _ in chain])
                )
            ).scalars().all()
        }
    for scope_type, scope_id in chain:          # top -> bottom = correct precedence
        p = rows.get((scope_type, scope_id))
        if p is not None:
            _apply(eff, p)
    return eff
