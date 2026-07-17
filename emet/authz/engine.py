"""The front gate. `authorize()` is called on every request, before the pipeline.

Returns a Decision. Deny reasons are written to the evidence log by the caller,
exactly like a policy.check() refusal — an authorization block is preventive
evidence, and preventive evidence that isn't logged is not a control.
"""
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import func, select

from ..db import session
from ..models import Interaction
from .resolver import EffectivePolicy, resolve_effective_policy


@dataclass
class Decision:
    allowed: bool
    reason: str
    effective: EffectivePolicy


def _start_of_day_utc() -> datetime:
    now = datetime.now(timezone.utc)
    return now.replace(hour=0, minute=0, second=0, microsecond=0)


def usage_today(email: str) -> dict:
    """Requests and tokens this user has spent since 00:00 UTC. Feeds daily limits."""
    since = _start_of_day_utc()
    with session() as s:
        requests = s.execute(
            select(func.count()).select_from(Interaction)
            .where(Interaction.user == email)
            .where(Interaction.ts >= since)
        ).scalar() or 0
        tokens = s.execute(
            select(func.coalesce(
                func.sum(Interaction.prompt_tokens + Interaction.completion_tokens), 0))
            .where(Interaction.user == email)
            .where(Interaction.ts >= since)
        ).scalar() or 0
    return {"requests": int(requests), "tokens": int(tokens)}


def authorize(principal, *, model: str | None = None, tool: str | None = None,
              feature: str | None = None, est_tokens: int = 0) -> Decision:
    """Resolve the effective policy and check this request against it."""
    eff = resolve_effective_policy(principal)

    if feature is not None and feature not in eff.features:
        return Decision(False, f"Feature '{feature}' is not permitted by policy.", eff)

    if model is not None and model not in eff.models:
        return Decision(
            False,
            f"Model '{model}' is not permitted for {principal.email} by policy.",
            eff)

    if tool is not None and tool not in eff.tools:
        return Decision(False, f"Tool '{tool}' is not permitted by policy.", eff)

    if eff.daily_request_limit is not None or eff.daily_token_limit is not None:
        used = usage_today(principal.email)
        if (eff.daily_request_limit is not None
                and used["requests"] >= eff.daily_request_limit):
            return Decision(
                False,
                f"Daily request limit reached "
                f"({used['requests']}/{eff.daily_request_limit}).", eff)
        if (eff.daily_token_limit is not None
                and used["tokens"] + est_tokens > eff.daily_token_limit):
            return Decision(
                False,
                f"Daily token limit reached "
                f"({used['tokens']}/{eff.daily_token_limit}).", eff)

    return Decision(True, "", eff)
