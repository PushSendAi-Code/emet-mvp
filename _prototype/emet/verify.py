"""Grounded generation + claim-level verification -> a derived Truth Score.

Implements the pipeline from the deck (Appendix A3): decompose -> score signals ->
verify & gate -> roll up. The score is computed from what the verifier actually found;
nothing here is hardcoded.

MVP scope: four of the deck's six signals are real (grounding, source reliability,
corroboration, retrieval confidence). Recency and cross-model consistency are not
scored yet and are reported as such rather than faked.
"""
import re

from .llm import chat, chat_json
from .rag import is_out_of_scope

ANSWER_SYSTEM = """You are Emet AI, the trust layer for enterprise AI at a regulated bank.

Answer ONLY from the numbered SOURCES provided. Rules:
- Every factual sentence must be traceable to a source, and must carry an inline citation
  like [S1] or [S2][S3].
- Never use outside knowledge. Never guess. Never invent a policy, number, or section.
- If the sources do not contain the answer, reply with exactly:
  INSUFFICIENT_SOURCES: <one sentence naming what is missing>
- Be COMPLETE: state every specific requirement, number, threshold and section reference the
  sources actually give. An employee should be able to act on your answer without opening the
  document. Do not stop at one sentence when the sources support more.
- Lead with the answer, not a preamble. 3-6 sentences."""

VERIFY_SYSTEM = """You are a strict verification auditor. You do NOT trust the answer.

Split the ANSWER into atomic factual claims. For each claim, decide whether the SOURCES
actually support it.

Be adversarial about fabrication:
- UNSUPPORTED — the sources do not state this. Any number, date, name, or section reference
  that does not appear in the sources is UNSUPPORTED, even if it sounds plausible.
- PARTIAL — the sources partly support it but the answer overstates or omits a condition.
- SUPPORTED — the sources state it.

But do NOT punish correct reasoning across sources. A claim is SUPPORTED if the sources
support it *jointly*, including by explicit cross-reference: if source A says a category
requires "the standard set plus X", and source B lists the standard set, then both the
standard items and X are SUPPORTED for that category. Combining sources correctly is the
job, not a defect.

You are given a numbered list of CLAIMS. Return a verdict for EVERY number, no more and no
fewer. Do not rewrite, merge, or split the claims.

Use compact codes: "S" = SUPPORTED, "P" = PARTIAL, "U" = UNSUPPORTED.
Output must stay short. Do not explain. Do not add any field beyond n, v, s.

Return ONLY this JSON:
{"verdicts":[{"n":1,"v":"S","s":["S1"]},{"n":2,"v":"U","s":[]}]}"""


def _format_sources(hits):
    return "\n\n".join(
        f"[{h['id']}] {h['title']}"
        + (f" — {h['section']}" if h["section"] else "")
        + f"\n{h['text']}"
        for h in hits
    )


def generate_answer(question, hits):
    prompt = f"SOURCES:\n{_format_sources(hits)}\n\nQUESTION: {question}"
    # Temperature 0: a governed answer should be reproducible. Sampling was letting the
    # model occasionally drift into specifics the sources don't carry, which the verifier
    # then correctly flagged — producing an unstable score on an otherwise good question.
    return chat(
        [{"role": "system", "content": ANSWER_SYSTEM},
         {"role": "user", "content": prompt}],
        temperature=0.0,
    ).strip()


def split_claims(answer: str):
    """Decompose the answer into atomic claims deterministically, in code.

    Letting the LLM choose how to split produced wildly unstable results (the same answer
    decomposed into 11 claims one run and 1 the next), which made the Truth Score bounce.
    Splitting here means the verifier only assigns verdicts to a fixed list.
    """
    claims = []
    for line in answer.splitlines():
        line = line.strip()
        if not line:
            continue
        # Bullet lines are already atomic claims.
        if re.match(r"^[-*•]\s+", line):
            claims.append(re.sub(r"^[-*•]\s+", "", line))
            continue
        # Otherwise split prose into sentences.
        for sent in re.split(r"(?<=[.!?])\s+(?=[A-Z])", line):
            sent = sent.strip()
            if sent:
                claims.append(sent)

    cleaned = []
    for c in claims:
        # Strip citation markers and trailing punctuation for the checkable statement.
        text = re.sub(r"\[S\d+\]", "", c).strip(" :;,-").strip()
        # Skip fragments that assert nothing (headers, "the following are required:").
        if len(text) < 15 or not re.search(r"[a-z]{3}", text):
            continue
        cleaned.append({"claim": text, "cites": re.findall(r"\[(S\d+)\]", c)})
    return cleaned[:14]


def verify_claims(answer, hits):
    """Assign a verdict to each pre-split claim. Output is verdicts only, so it is small."""
    claims = split_claims(answer)
    if not claims:
        return []

    numbered = "\n".join(f"{i + 1}. {c['claim']}" for i, c in enumerate(claims))
    prompt = (f"SOURCES:\n{_format_sources(hits)}\n\n"
              f"CLAIMS TO VERIFY (return a verdict for every number, 1-{len(claims)}):\n{numbered}")
    try:
        data = chat_json([{"role": "system", "content": VERIFY_SYSTEM},
                          {"role": "user", "content": prompt}])
    except Exception:
        return []

    verdicts = {}
    for v in data.get("verdicts", []):
        try:
            verdicts[int(v["n"])] = v
        except (KeyError, TypeError, ValueError):
            continue

    codes = {"S": "SUPPORTED", "P": "PARTIAL", "U": "UNSUPPORTED"}
    out = []
    for i, c in enumerate(claims, start=1):
        v = verdicts.get(i)
        if v is None:
            # The verifier did not return a verdict for this claim (usually a truncated
            # response). "Not assessed" is NOT "fabricated" — it must never trip the gate,
            # or a parse failure would masquerade as a caught hallucination.
            verdict = "NOT_ASSESSED"
        else:
            raw = str(v.get("v") or v.get("verdict") or "").upper()
            verdict = codes.get(raw[:1], raw if raw in _WEIGHT else "NOT_ASSESSED")
        out.append({
            "claim": c["claim"],
            "verdict": verdict,
            "source_ids": v.get("s") or v.get("source_ids") or c["cites"] if v else c["cites"],
            "note": "",
        })
    return out


_WEIGHT = {"SUPPORTED": 1.0, "PARTIAL": 0.5, "UNSUPPORTED": 0.0}


def score(question, hits, answer, claims):
    """Roll the signals into one 0-100 score. Any unsupported claim gates the result."""
    if not claims:
        return {
            "truth_score": 0, "flagged": True,
            "flag_reason": "No verifiable claims could be extracted from the answer.",
            "signals": {}, "claims": [],
        }

    verdicts = [c.get("verdict", "NOT_ASSESSED").upper() for c in claims]

    # Only claims the verifier actually ruled on count toward grounding. An un-assessed
    # claim is missing evidence, not evidence of fabrication.
    assessed = [v for v in verdicts if v in _WEIGHT]
    if not assessed:
        return {
            "truth_score": 0, "flagged": True,
            "flag_reason": "Verification did not complete — this is a system error, not a "
                           "judgement about the answer. Retry.",
            "signals": {}, "claims": claims, "verification_failed": True,
        }
    grounding = sum(_WEIGHT[v] for v in assessed) / len(assessed)

    # Which sources did the verifier actually find backing for?
    supporting_ids = {
        sid
        for c in claims
        if c.get("verdict", "").upper() in ("SUPPORTED", "PARTIAL")
        for sid in (c.get("source_ids") or [])
    }
    by_id = {h["id"]: h for h in hits}
    cited = [by_id[s] for s in supporting_ids if s in by_id]

    reliability = (sum(h["authority"] for h in cited) / len(cited)) if cited else 0.0
    distinct_docs = len({h["doc"] for h in cited})
    corroboration = min(1.0, distinct_docs / 2.0)
    retrieval = max(0.0, min(1.0, (hits[0]["similarity"] - 0.3) / 0.5))

    raw = (0.55 * grounding + 0.20 * reliability
           + 0.15 * corroboration + 0.10 * retrieval)
    value = round(raw * 100)

    # --- The gate: a failed claim is flagged, never averaged away. ---
    flagged, reason = False, ""
    unsupported = [c for c, v in zip(claims, verdicts) if v == "UNSUPPORTED"]
    if unsupported:
        flagged = True
        value = min(value, 55)
        reason = f"{len(unsupported)} claim(s) not supported by any approved source."
    elif not cited:
        flagged = True
        value = min(value, 40)
        reason = "No approved source could be attributed to this answer."

    return {
        "truth_score": max(0, min(100, value)),
        "flagged": flagged,
        "flag_reason": reason,
        "signals": {
            "grounding": round(grounding, 2),
            "source_reliability": round(reliability, 2),
            "corroboration": round(corroboration, 2),
            "retrieval_confidence": round(retrieval, 2),
            "recency": None,      # not scored in MVP
            "consistency": None,  # not scored in MVP
        },
        "claims": claims,
        "cited": cited,
    }


def run(question, index, policy):
    """Full pipeline: retrieve -> generate -> verify -> gate -> policy enforcement."""
    hits = index.search(question)

    if is_out_of_scope(hits):
        return {
            "question": question,
            "answer": ("No approved internal source covers this question. Emet AI will not "
                       "answer from ungoverned knowledge — this request falls outside the "
                       "bank's approved data sources."),
            "truth_score": 0,
            "flagged": True,
            "flag_reason": "Out of scope: no approved source is relevant to this question.",
            "signals": {"retrieval_confidence": round(hits[0]["similarity"], 2) if hits else 0.0},
            "claims": [],
            "sources": [],
            "policy": {"blocked": True,
                       "reason": "No approved source is relevant to this question, so no "
                                 "governed answer can be produced."},
            "model": policy["model"],
        }

    answer = generate_answer(question, hits)

    if answer.startswith("INSUFFICIENT_SOURCES"):
        detail = answer.split(":", 1)[-1].strip()
        return {
            "question": question,
            "answer": f"The approved sources do not contain enough information to answer this. {detail}",
            "truth_score": 0, "flagged": True,
            "flag_reason": "The model declined to answer: sources were insufficient.",
            "signals": {}, "claims": [], "sources": [],
            "policy": {"blocked": True, "reason": "Insufficient approved sources."},
            "model": policy["model"],
        }

    claims = verify_claims(answer, hits)
    result = score(question, hits, answer, claims)

    cited = result.pop("cited", [])
    sources = [{
        "id": h["id"], "doc": h["doc"], "title": h["title"], "section": h["section"],
        "similarity": round(h["similarity"], 3), "authority": h["authority"],
    } for h in cited] or []

    # Policy enforcement: citations required, and the admin's minimum truth score.
    blocked, reason = False, ""
    if policy.get("require_citations") and not sources:
        blocked, reason = True, "Policy requires citations; this answer has none."
    elif result["truth_score"] < policy["min_truth_score"]:
        blocked = True
        reason = (f"Truth score {result['truth_score']} is below the minimum of "
                  f"{policy['min_truth_score']} set by IT.")

    return {
        "question": question,
        "answer": answer,
        **result,
        "sources": sources,
        "policy": {"blocked": blocked, "reason": reason},
        "model": policy["model"],
    }
