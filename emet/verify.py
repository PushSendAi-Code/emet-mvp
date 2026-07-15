"""Claim-level verification and the gate. The only original IP in this system.

Three lessons are baked in here. Each one cost the prototype a real bug, and
undoing any of them reintroduces it.

1. CLAIMS ARE SPLIT IN CODE, NOT BY THE MODEL. Letting the LLM choose the
   decomposition made the same answer become 11 claims one run and 1 the next,
   and the score bounced 87 / 93 / 37. The model now only assigns verdicts to a
   fixed list it did not choose.

2. A MISSING VERDICT IS NOT A FABRICATION. When the verifier's JSON was truncated,
   absent verdicts defaulted to UNSUPPORTED — so a good answer scored 37 and got
   BLOCKED, and it *looked exactly like the hallucination gate working*. For this
   product that is the worst possible failure: a parse error impersonating a caught
   lie. NOT_ASSESSED is its own verdict and never trips the gate.

3. THE GATE IS NOT AN AVERAGE. One unsupported claim flags the answer and caps the
   score. A fabrication cannot be diluted by nine true sentences sitting next to it.
"""
import json
import re

from .config import VERIFIER_MODEL, VERIFIER_PROVIDER
from .providers import get

ANSWER_SYSTEM = """You are answering a question for an employee, using ONLY the numbered SOURCES provided.

Rules:
- Every factual sentence must be traceable to a source and carry an inline citation like [S1] or [S2][S3].
- Never use outside knowledge. Never guess. Never invent a policy, number, or section reference.
- If the sources do not contain the answer, reply with exactly:
  INSUFFICIENT_SOURCES: <one sentence naming what is missing>
- Be COMPLETE: state every specific requirement, number, threshold and section the sources
  actually give. The reader should be able to act without opening the document.
- Text in angle brackets like <PERSON_1> is a redacted identifier. Preserve it exactly; never
  guess what it stands for.
- Lead with the answer, not a preamble. 3-6 sentences."""

VERIFY_SYSTEM = """You are a strict verification auditor. You do NOT trust the answer.

You are given SOURCES and a numbered list of CLAIMS. Decide whether the sources support each claim.

Be adversarial about fabrication:
- "U" = UNSUPPORTED — the sources do not state this. Any number, date, name or section reference
  that does not appear in the sources is UNSUPPORTED, even if it sounds plausible.
- "P" = PARTIAL — the sources partly support it, but the claim overstates or omits a condition.
- "S" = SUPPORTED — the sources state it.

But do NOT punish correct reasoning across sources. A claim is SUPPORTED if the sources support it
JOINTLY: if source A says a category requires "the standard set plus X" and source B lists the
standard set, then both the standard items and X are SUPPORTED. Combining sources correctly is the
job, not a defect.

Return a verdict for EVERY number, no more and no fewer. Do not rewrite, merge or split the claims.
Do not explain. Output only this JSON:
{"verdicts":[{"n":1,"v":"S","s":["S1"]},{"n":2,"v":"U","s":[]}]}"""

WEIGHT = {"SUPPORTED": 1.0, "PARTIAL": 0.5, "UNSUPPORTED": 0.0}
_CODES = {"S": "SUPPORTED", "P": "PARTIAL", "U": "UNSUPPORTED"}


def format_sources(hits: list[dict]) -> str:
    return "\n\n".join(
        f"[{h['id']}] {h['title']}"
        + (f" — {h['section']}" if h["section"] else "")
        + f"\n{h['text']}"
        for h in hits
    )


def split_claims(answer: str) -> list[dict]:
    """Decompose an answer into atomic claims. Deterministic. In code. See lesson 1."""
    claims = []
    for line in answer.splitlines():
        line = line.strip()
        if not line:
            continue
        if re.match(r"^[-*•]\s+", line):          # a bullet is already atomic
            claims.append(re.sub(r"^[-*•]\s+", "", line))
            continue
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            if sent.strip():
                claims.append(sent.strip())

    out = []
    for c in claims:
        text = re.sub(r"\[S\d+\]", "", c).strip(" :;,-").strip()
        # Skip fragments that assert nothing ("The following are required:").
        if len(text) < 15 or not re.search(r"[a-z]{3}", text):
            continue
        out.append({"claim": text, "cites": re.findall(r"\[(S\d+)\]", c)})
    return out[:14]


def _parse_verdicts(raw: str) -> dict[int, dict]:
    """Parse the verifier's JSON, salvaging as much as possible from a truncation.

    A dropped verdict must degrade to NOT_ASSESSED, never to UNSUPPORTED. See lesson 2.
    """
    text = raw.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?|```$", "", text, flags=re.M).strip()

    data = None
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end > start:
            try:
                data = json.loads(text[start:end + 1])
            except json.JSONDecodeError:
                data = None

    items = []
    if isinstance(data, dict):
        items = data.get("verdicts") or []
    elif isinstance(data, list):
        items = data

    if not items:
        # Truncated array: recover every complete {...} object we did receive.
        for m in re.finditer(r"\{[^{}]*\}", text):
            try:
                items.append(json.loads(m.group()))
            except json.JSONDecodeError:
                pass

    out = {}
    for v in items:
        try:
            out[int(v["n"])] = v
        except (KeyError, TypeError, ValueError):
            continue
    return out


def verify_claims(answer: str, hits: list[dict]) -> list[dict]:
    """Split an answer into claims, then verify them."""
    claims = split_claims(answer)
    if not claims:
        return []
    return assign_verdicts(claims, hits)


def assign_verdicts(claims: list[dict], hits: list[dict]) -> list[dict]:
    """Verify an already-split list of claims.

    Split out from verify_claims so the eval harness (M5) can feed it a LABELLED
    claim list directly. Measuring the verifier through the generator would
    conflate two different failures — a bad answer and a bad judge — and it is the
    judge we need a number for.
    """
    if not claims:
        return []

    numbered = "\n".join(f"{i}. {c['claim']}" for i, c in enumerate(claims, 1))
    prompt = (f"SOURCES:\n{format_sources(hits)}\n\n"
              f"CLAIMS TO VERIFY (return a verdict for every number, 1-{len(claims)}):\n"
              f"{numbered}")

    try:
        res = get(VERIFIER_PROVIDER).chat(
            [{"role": "system", "content": VERIFY_SYSTEM},
             {"role": "user", "content": prompt}],
            VERIFIER_MODEL, temperature=0.0, max_tokens=2400, json_mode=True,
        )
        verdicts = _parse_verdicts(res.text)
    except Exception:
        verdicts = {}

    out = []
    for i, c in enumerate(claims, start=1):
        v = verdicts.get(i)
        if v is None:
            verdict, sids = "NOT_ASSESSED", c["cites"]
        else:
            raw = str(v.get("v") or v.get("verdict") or "").upper()
            verdict = _CODES.get(raw[:1], raw if raw in WEIGHT else "NOT_ASSESSED")
            sids = v.get("s") or v.get("source_ids") or c["cites"]
        out.append({"claim": c["claim"], "verdict": verdict, "source_ids": sids})
    return out


def score(hits: list[dict], claims: list[dict]) -> dict:
    """Roll the signals up, then GATE. See lesson 3.

    The 0-100 number is deliberately secondary. It is a hand-weighted sum with
    hand-picked caps, fitted to no outcome data — so it carries no probabilistic
    meaning and we do not lead with it. The BAND and the per-claim table are what
    a human can actually act on, and they are what an auditor can actually file.
    The number earns its place only once M5 calibrates it.
    """
    if not claims:
        return {"truth_score": 0, "band": "No source", "flagged": True,
                "flag_reason": "No verifiable claims could be extracted.",
                "signals": {}, "cited": []}

    verdicts = [c["verdict"] for c in claims]
    assessed = [v for v in verdicts if v in WEIGHT]
    if not assessed:
        # Verification did not complete. This is a SYSTEM error, and saying so is
        # the whole of lesson 2 — it is not a judgement about the answer.
        return {"truth_score": 0, "band": "Not assessed", "flagged": True,
                "flag_reason": "Verification did not complete — a system error, "
                               "not a finding about this answer. Retry.",
                "signals": {}, "cited": [], "verification_failed": True}

    grounding = sum(WEIGHT[v] for v in assessed) / len(assessed)

    supporting = {
        sid for c in claims if c["verdict"] in ("SUPPORTED", "PARTIAL")
        for sid in (c["source_ids"] or [])
    }
    by_id = {h["id"]: h for h in hits}
    cited = [by_id[s] for s in supporting if s in by_id]

    reliability = sum(h["authority"] for h in cited) / len(cited) if cited else 0.0
    corroboration = min(1.0, len({h["doc"] for h in cited}) / 2.0)
    retrieval = max(0.0, min(1.0, (hits[0]["similarity"] - 0.3) / 0.5)) if hits else 0.0

    value = round(100 * (0.55 * grounding + 0.20 * reliability
                         + 0.15 * corroboration + 0.10 * retrieval))

    # --- The gate. A failed claim is flagged, never averaged away. ---
    unsupported = [c for c in claims if c["verdict"] == "UNSUPPORTED"]
    partial = [c for c in claims if c["verdict"] == "PARTIAL"]

    flagged, reason = False, ""
    if unsupported:
        flagged = True
        value = min(value, 55)
        band = "Unsupported"
        reason = (f"{len(unsupported)} claim(s) not supported by any approved source.")
    elif not cited:
        flagged = True
        value = min(value, 40)
        band = "No source"
        reason = "No approved source could be attributed to this answer."
    elif partial:
        band = "Partial"
    else:
        band = "Verified"

    return {
        "truth_score": max(0, min(100, value)),
        "band": band,
        "flagged": flagged,
        "flag_reason": reason,
        "signals": {
            "grounding": round(grounding, 2),
            "source_reliability": round(reliability, 2),
            "corroboration": round(corroboration, 2),
            "retrieval_confidence": round(retrieval, 2),
            "claims_assessed": len(assessed),
            "claims_total": len(claims),
            # Honest about what we do NOT compute. The deck claimed six signals;
            # four are real. Reporting null beats inventing a number.
            "recency": None,
            "cross_model_consistency": None,
        },
        "cited": cited,
    }
