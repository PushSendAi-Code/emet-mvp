"""Writing and reading the evidence. The commercial core.

Every path through the gateway ends here — the answered ones, the refused ones,
and the ones that failed upstream. An audit trail with survivorship bias is not
an audit trail.
"""
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select

from .db import session
from .models import Claim, Interaction, Review


def record(*, user, question, answer="", assistant="", provider="",
           model_requested="", model_attested="", attested=False,
           blocked=False, block_reason="", redactions=None, sources=None,
           truth_score=0, band="", flagged=False, flag_reason="",
           signals=None, claims=None, latency_ms=0,
           prompt_tokens=0, completion_tokens=0,
           org_id=None, user_id=None) -> int:
    """Append one interaction. Returns its id. Never updates an existing row."""
    with session() as s:
        row = Interaction(
            user=user, question=question, answer=answer,
            org_id=org_id, user_id=user_id,
            assistant=assistant, provider=provider,
            model_requested=model_requested, model_attested=model_attested,
            attested=attested,
            blocked=blocked, block_reason=block_reason,
            redactions=redactions or [], sources=sources or [],
            truth_score=truth_score, band=band,
            flagged=flagged, flag_reason=flag_reason, signals=signals or {},
            latency_ms=latency_ms,
            prompt_tokens=prompt_tokens, completion_tokens=completion_tokens,
        )
        for i, c in enumerate(claims or [], start=1):
            row.claims.append(Claim(
                idx=i, text=c["claim"], verdict=c["verdict"],
                source_ids=c.get("source_ids") or [],
            ))
        s.add(row)
        s.commit()
        return row.id


def review(interaction_id: int, reviewer: str, decision: str, note: str = "") -> int:
    """Human oversight, appended as a new fact.

    ISO 42001 A.8.4: override records are the first evidence an auditor asks for.
    Note this does NOT mutate the Interaction — the machine's verdict and the
    human's disagreement with it are both true, and both are kept.
    """
    with session() as s:
        r = Review(interaction_id=interaction_id, reviewer=reviewer,
                   decision=decision, note=note)
        s.add(r)
        s.commit()
        return r.id


def query(*, since=None, until=None, user=None, model=None, band=None,
          flagged=None, blocked=None, redacted_only=False, limit=200,
          org_id=None):
    """The examiner view.

    Shaped by the question a compliance officer actually gets asked:

        "Show me every AI interaction that touched customer data last quarter.
         Which models? What was redacted? What was blocked? Which answers were
         flagged unsupported, and who reviewed them?"

    Today that question has no answer at most companies. That is the product.
    """
    with session() as s:
        q = select(Interaction).order_by(Interaction.ts.desc())
        if since:
            q = q.where(Interaction.ts >= since)
        if until:
            q = q.where(Interaction.ts <= until)
        if user:
            q = q.where(Interaction.user == user)
        if org_id is not None:
            # Tenant boundary: a non-admin examiner sees only their organization.
            q = q.where(Interaction.org_id == org_id)
        if model:
            # Match on what ACTUALLY ran, not what was requested.
            q = q.where(Interaction.model_attested.ilike(f"%{model}%"))
        if band:
            q = q.where(Interaction.band == band)
        if flagged is not None:
            q = q.where(Interaction.flagged == flagged)
        if blocked is not None:
            q = q.where(Interaction.blocked == blocked)
        if redacted_only:
            # "Show me everything that touched customer data" — the first thing an
            # examiner asks for.
            q = q.where(func.json_array_length(Interaction.redactions) > 0)
        rows = s.execute(q.limit(limit)).scalars().all()
        return [_serialize(s, r) for r in rows]


def _serialize(s, r: Interaction) -> dict:
    return {
        "id": r.id,
        "ts": r.ts.isoformat(),
        "user": r.user,
        "org_id": r.org_id,
        "user_id": r.user_id,
        "question": r.question,
        "answer": r.answer,
        "assistant": r.assistant,
        "provider": r.provider,
        "model_requested": r.model_requested,
        "model_attested": r.model_attested,
        "attested": r.attested,
        "blocked": r.blocked,
        "block_reason": r.block_reason,
        "redactions": r.redactions,
        "sources": r.sources,
        "truth_score": r.truth_score,
        "band": r.band,
        "flagged": r.flagged,
        "flag_reason": r.flag_reason,
        "signals": r.signals,
        "latency_ms": r.latency_ms,
        "claims": [
            {"idx": c.idx, "claim": c.text, "verdict": c.verdict,
             "source_ids": c.source_ids}
            for c in sorted(r.claims, key=lambda c: c.idx)
        ],
        "reviews": [
            {"ts": rv.ts.isoformat(), "reviewer": rv.reviewer,
             "decision": rv.decision, "note": rv.note}
            for rv in r.reviews
        ],
    }


def overview(days: int = 30) -> dict:
    """Aggregate stats for the admin dashboard. One pass over the window."""
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with session() as s:
        rows = s.execute(
            select(Interaction).where(Interaction.ts >= since)
        ).scalars().all()

    total = len(rows)
    blocked = sum(1 for r in rows if r.blocked)
    flagged = sum(1 for r in rows if r.flagged and not r.blocked)
    pii_hits = sum(1 for r in rows if r.redactions)
    pii_entities = sum(x.get("count", 0) for r in rows for x in (r.redactions or []))
    drift = sum(1 for r in rows if r.model_attested and not r.attested)
    tokens = sum((r.prompt_tokens + r.completion_tokens) for r in rows)
    latencies = sorted(r.latency_ms for r in rows if r.latency_ms and not r.blocked)

    def pct(n):
        return latencies[min(len(latencies) - 1, int(len(latencies) * n))] if latencies else 0

    by_user: dict[str, int] = {}
    by_model: dict[str, int] = {}
    by_band: dict[str, int] = {}
    for r in rows:
        by_user[r.user] = by_user.get(r.user, 0) + 1
        m = r.model_attested or ("(refused)" if r.blocked else "unknown")
        by_model[m] = by_model.get(m, 0) + 1
        by_band[r.band or "—"] = by_band.get(r.band or "—", 0) + 1

    top = lambda d: sorted(d.items(), key=lambda kv: -kv[1])  # noqa: E731

    # Illustrative spend. Token prices move constantly; this is for the demo's
    # cost panel, not a bill. Deliberately flagged as such in the UI.
    est_cost = tokens / 1_000_000 * 0.60

    return {
        "window_days": days,
        "totals": {
            "interactions": total,
            "answered": total - blocked,
            "blocked": blocked,
            "flagged": flagged,
            "pii_interactions": pii_hits,
            "pii_entities": pii_entities,
            "version_drift": drift,
            "tokens": tokens,
            "est_cost_usd": round(est_cost, 2),
        },
        "latency_ms": {"p50": pct(0.50), "p95": pct(0.95)},
        "top_users": [{"user": u, "count": c} for u, c in top(by_user)[:6]],
        "by_model": [{"model": m, "count": c} for m, c in top(by_model)],
        "by_band": [{"band": b, "count": c} for b, c in top(by_band)],
    }


def confabulation_rate(days: int = 30, threshold: float = 0.05) -> dict:
    """The measured hallucination rate, per model, over time.

    This is the artifact NIST AI 600-1 actually asks for — "measure and monitor
    confabulation rates, set acceptable error thresholds" — and it is the one
    thing no competitor in the governance lane can manufacture. Purview,
    Netskope, and WitnessAI can all tell an examiner that a prompt happened.
    None of them can tell you what fraction of your AI's answers were unsupported
    by your own documents, because none of them check.

    Denominator is deliberately *verified* interactions only: an interaction that
    was blocked, or that had no source to check against, is not evidence about the
    model's truthfulness either way. Inflating the denominator to flatter the rate
    would be the exact sin this product exists to catch.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    with session() as s:
        rows = s.execute(
            select(Interaction)
            .where(Interaction.ts >= since)
            .where(Interaction.blocked.is_(False))
            .where(Interaction.band.in_(["Verified", "Partial", "Unsupported"]))
        ).scalars().all()

        by_model: dict[str, dict] = {}
        for r in rows:
            m = r.model_attested or r.model_requested or "unknown"
            b = by_model.setdefault(m, {"verified": 0, "flagged": 0, "total": 0})
            b["total"] += 1
            if r.flagged:
                b["flagged"] += 1
            else:
                b["verified"] += 1

    out = []
    for model, b in sorted(by_model.items()):
        rate = b["flagged"] / b["total"] if b["total"] else 0.0
        out.append({
            "model": model,
            "verified_interactions": b["total"],
            "with_unsupported_claim": b["flagged"],
            "confabulation_rate": round(rate, 4),
            "threshold": threshold,
            "breach": rate > threshold,
        })

    total = sum(b["total"] for b in by_model.values())
    flagged = sum(b["flagged"] for b in by_model.values())
    overall = flagged / total if total else 0.0
    return {
        "window_days": days,
        "threshold": threshold,
        "overall": {
            "verified_interactions": total,
            "with_unsupported_claim": flagged,
            "confabulation_rate": round(overall, 4),
            "breach": overall > threshold,
        },
        "by_model": out,
    }
