"""The trust layer, end to end.

    question
       -> policy gateway      (refuse disallowed assistants BEFORE any call)
       -> redact              (identifiers never leave the building)
       -> retrieve            (approved sources only)
       -> generate            (the ORG'S chosen model; we never author)
       -> verify              (claim-level, adversarial)
       -> gate                (an unsupported claim is flagged, never averaged)
       -> rehydrate           (real values restored locally)
       -> EVIDENCE            (every path, including the refused ones)

Every branch below ends in a call to evidence.record(). That is not tidiness — an
audit trail that only records the successes is worse than none, because it looks
complete.
"""
import time

from . import evidence, policy, redact, retrieval, verify
from .providers import ProviderError, RateLimited, chat, resolve


def ask_via_web(question: str, *, source: str = "ChatGPT (web)",
                user: str = "unknown") -> dict:
    """The founder's flow: our layer GOVERNS what goes out, then ChatGPT/Claude
    generates via the user's own subscription, then we VERIFY the result.

        question
          -> redact PII      (our governance layer — the prompt is cleaned BEFORE
                              it reaches ChatGPT; this is the real "govern what goes")
          -> drive ChatGPT/Claude in a logged-in browser (no API key)
          -> re-hydrate      (real values restored locally)
          -> verify + gate   (against the approved corpus)
          -> evidence

    Demo path. See emet/browser.py for why this is not a production foundation.
    """
    import time

    from . import browser, governor

    t0 = time.time()

    def elapsed():
        return int((time.time() - t0) * 1000)

    # STEP 1 — GOVERN THE REQUEST with an NVIDIA/Llama model, BEFORE anything is sent.
    # This is the semantic layer Presidio cannot be: it classifies the request by
    # MEANING and decides what may happen to it.
    gov = governor.govern_request(question)

    if gov["decision"] == "block":
        iid = evidence.record(
            user=user, question=question, assistant=source, provider="governed",
            blocked=True, block_reason=gov["reason"], band="Blocked", flagged=True,
            flag_reason=f"Governor blocked ({gov['classification']}): {gov['reason']}",
            signals={"governance": gov}, latency_ms=elapsed(),
        )
        return {"id": iid, "blocked": True, "answer": gov["reason"], "band": "Blocked",
                "source": source, "governance": gov, "claims": [], "sources": [],
                "redactions": [], "latency_ms": elapsed()}

    if gov["decision"] == "private_only":
        # Restricted by meaning — it must NOT reach ChatGPT/Claude. Answer with the
        # SELF-HOSTED model instead, so nothing leaves the building. This is the whole
        # point of a governance layer: sensitive work is routed, not just logged.
        res = run(question, assistant="Qwen 2.5 (private)", user=user)
        res["governance"] = gov
        res["source"] = "Qwen 2.5 (private)"
        res["rerouted"] = True
        res["reroute_note"] = (f"{gov['classification']} — kept off {source} and "
                               f"answered by the self-hosted model. {gov['reason']}")
        return res

    # decision is allow / redact -> proceed to ChatGPT.
    # STEP 2 — GOVERN WHAT LEAVES: redact identifiers before the prompt reaches ChatGPT.
    # Emet is upstream of the send, so this genuinely PREVENTS the leak (the extension
    # path can only warn after the fact).
    red = redact.redact(question)

    try:
        raw_answer = browser.ask_web(red.text, source=source)
    except browser.BrowserError as e:
        iid = evidence.record(
            user=user, question=red.text, assistant=source, provider="web-automation",
            redactions=red.found, blocked=True, block_reason=str(e),
            band="Error", flagged=True, flag_reason="Web session error, not a "
            "verification failure.", latency_ms=elapsed(),
        )
        return {"id": iid, "blocked": True, "answer": str(e), "band": "Error",
                "source": source, "governance": gov, "redactions": red.found,
                "latency_ms": elapsed()}

    # Re-hydrate the ANSWER on our side. ChatGPT only ever saw placeholders.
    answer = redact.strip_placeholders(redact.rehydrate(raw_answer, red.mapping))

    # Verify against the approved corpus, exactly like any other answer.
    hits = retrieval.search(red.text)
    if retrieval.is_out_of_scope(hits):
        iid = evidence.record(
            user=user, question=red.text, answer=answer, assistant=source,
            provider="web-automation", model_attested=source, redactions=red.found,
            band="No source", flagged=False,
            flag_reason="Outside the approved corpus — governed and logged, not verifiable.",
            signals={"web_automation": True, "governance": gov}, latency_ms=elapsed(),
        )
        return {"id": iid, "answer": answer, "band": "No source", "truth_score": 0,
                "flagged": False, "verifiable": False, "source": source,
                "governance": gov, "redactions": red.found, "claims": [],
                "sources": [], "latency_ms": elapsed()}

    claims = verify.verify_claims(answer, hits)
    scored = verify.score(hits, claims)
    for c in claims:
        c["claim"] = redact.strip_placeholders(redact.rehydrate(c["claim"], red.mapping))
    sources = [{"id": h["id"], "doc": h["doc"], "title": h["title"],
                "section": h["section"], "similarity": round(h["similarity"], 3),
                "authority": h["authority"]}
               for h in scored.pop("cited", [])]

    iid = evidence.record(
        user=user, question=red.text, answer=answer, assistant=source,
        provider="web-automation", model_attested=source, redactions=red.found,
        sources=sources, truth_score=scored["truth_score"], band=scored["band"],
        flagged=scored["flagged"], flag_reason=scored["flag_reason"],
        signals={**scored["signals"], "web_automation": True, "governance": gov},
        claims=claims, latency_ms=elapsed(),
    )
    return {"id": iid, "answer": answer, "source": source, "verifiable": True,
            "governance": gov, "redactions": red.found, "sources": sources,
            "claims": claims, "latency_ms": elapsed(), **scored}


def govern_external(question: str, answer: str, *, source: str = "ChatGPT (web)",
                    user: str = "unknown") -> dict:
    """Govern and verify an answer Emet did NOT generate.

    This is the browser-extension path: the employee used their own ChatGPT/Claude
    web subscription, and Emet checks the result after the fact. We did not make the
    generation, so there is no model to route to and no data we can stop from
    leaving — that already happened. What we CAN do, and what the evidence log needs:

      - detect PII that was in the prompt (so we can WARN, and record the exposure)
      - retrieve the approved sources the answer SHOULD rest on
      - verify the external answer's claims against them
      - write the whole thing to the same evidence log as a governed interaction

    True prevention (blocking the paste before it reaches ChatGPT) needs submit-time
    interception in the extension and is a separate, harder step. This records and
    verifies; it does not prevent. Be honest about that in the UI.
    """
    t0 = time.time()

    def elapsed():
        return int((time.time() - t0) * 1000)

    # PII the prompt exposed to the external tool. We cannot un-send it; we can flag
    # it. The `found` list is what makes "your prompt leaked 2 identifiers" possible.
    red = redact.redact(question)

    hits = retrieval.search(question)
    if retrieval.is_out_of_scope(hits):
        # No corpus to check against — governance still applies, verification cannot.
        iid = evidence.record(
            user=user, question=red.text, answer=answer,
            assistant=source, provider="external", model_attested=source,
            redactions=red.found, band="No source", flagged=False,
            flag_reason="Outside the approved corpus — logged and governed, not verifiable.",
            signals={"external": True},
            latency_ms=elapsed(),
        )
        return {"id": iid, "band": "No source", "truth_score": 0, "flagged": False,
                "external": True, "verifiable": False, "claims": [], "sources": [],
                "redactions": red.found, "source": source,
                "note": "No approved source covers this. Governed and logged, "
                        "but there is nothing to verify the answer against.",
                "latency_ms": elapsed()}

    claims = verify.verify_claims(answer, hits)
    scored = verify.score(hits, claims)

    sources = [{"id": h["id"], "doc": h["doc"], "title": h["title"],
                "section": h["section"], "similarity": round(h["similarity"], 3),
                "authority": h["authority"]}
               for h in scored.pop("cited", [])]

    iid = evidence.record(
        user=user, question=red.text, answer=answer,
        assistant=source, provider="external", model_attested=source,
        redactions=red.found, sources=sources,
        truth_score=scored["truth_score"], band=scored["band"],
        flagged=scored["flagged"], flag_reason=scored["flag_reason"],
        signals={**scored["signals"], "external": True}, claims=claims,
        latency_ms=elapsed(),
    )
    return {"id": iid, "external": True, "verifiable": True,
            "redactions": red.found, "sources": sources, "claims": claims,
            "source": source, "latency_ms": elapsed(), **scored}


def run(question: str, *, assistant: str | None = None, user: str = "unknown",
        do_verify: bool = True, org_id: int | None = None,
        user_id: int | None = None) -> dict:
    t0 = time.time()

    # Tenancy stamp, threaded into every evidence.record() below so the examiner
    # view can scope by organization and attribute to the authenticated principal.
    ev = {"org_id": org_id, "user_id": user_id}

    def elapsed():
        return int((time.time() - t0) * 1000)

    # --- 1. Policy gateway. Refuse before anything leaves. ---
    decision = policy.check(assistant)
    if not decision.allowed:
        iid = evidence.record(
            user=user, question=question, assistant=assistant or "",
            blocked=True, block_reason=decision.reason,
            band="Blocked", flagged=True, flag_reason=decision.reason,
            latency_ms=elapsed(), **ev,
        )
        return {"id": iid, "blocked": True, "answer": decision.reason,
                "band": "Blocked", "block_reason": decision.reason,
                "flagged": True, "flag_reason": decision.reason,
                "truth_score": 0, "claims": [], "sources": [],
                "assistant": assistant, "latency_ms": elapsed()}

    name = decision.assistant
    provider_name, model_id, _ = resolve(name)

    # --- 2. Redact. What leaves is placeholders. ---
    red = redact.redact(question) if policy.STATE["redact_pii"] else redact.Redaction(
        question, {}, [])

    # --- 3. Retrieve. No corpus, no verdict. ---
    hits = retrieval.search(red.text)
    if retrieval.is_out_of_scope(hits):
        msg = ("No approved internal source covers this question. Emet will not "
               "answer from ungoverned knowledge.")
        iid = evidence.record(
            user=user, question=red.text, answer=msg, assistant=name,
            provider=provider_name, model_requested=model_id,
            blocked=True, block_reason="Out of scope: no approved source is relevant.",
            redactions=red.found, band="No source", flagged=True,
            flag_reason="Out of scope: no approved source is relevant.",
            signals={"retrieval_confidence": round(hits[0]["similarity"], 3) if hits else 0.0},
            latency_ms=elapsed(), **ev,
        )
        return {"id": iid, "blocked": True, "answer": msg, "band": "No source",
                "flagged": True,
                "flag_reason": "Out of scope: no approved source is relevant.",
                "truth_score": 0, "claims": [], "sources": [], "assistant": name,
                "redactions": red.found, "latency_ms": elapsed()}

    # --- 4. Generate on the ORG'S chosen model. We are not the author. ---
    prompt = f"SOURCES:\n{verify.format_sources(hits)}\n\nQUESTION: {red.text}"
    try:
        res = chat(
            name,
            [{"role": "system", "content": verify.ANSWER_SYSTEM},
             {"role": "user", "content": prompt}],
            temperature=0.0, max_tokens=900,
        )
    except (RateLimited, ProviderError) as e:
        iid = evidence.record(
            user=user, question=red.text, assistant=name, provider=provider_name,
            model_requested=model_id, redactions=red.found,
            blocked=True, block_reason=f"Upstream provider error: {e}",
            band="Error", flagged=True,
            flag_reason="Upstream error — NOT a verification failure.",
            latency_ms=elapsed(), **ev,
        )
        return {"id": iid, "blocked": True, "answer": str(e), "band": "Error",
                "truth_score": 0, "claims": [], "sources": [], "assistant": name,
                "rate_limited": isinstance(e, RateLimited), "latency_ms": elapsed()}

    answer_raw = res.text.strip()

    # The model declined for want of sources. That is a success, not a failure.
    if answer_raw.startswith("INSUFFICIENT_SOURCES"):
        detail = answer_raw.split(":", 1)[-1].strip()
        msg = f"The approved sources do not contain enough information. {detail}"
        iid = evidence.record(
            user=user, question=red.text, answer=msg, assistant=name,
            provider=provider_name, model_requested=model_id,
            model_attested=res.model_id, attested=res.attested,
            redactions=red.found, band="No source", flagged=True,
            flag_reason="The model declined: sources were insufficient.",
            latency_ms=elapsed(), prompt_tokens=res.prompt_tokens,
            completion_tokens=res.completion_tokens, **ev,
        )
        return {"id": iid, "blocked": False, "answer": msg, "band": "No source",
                "truth_score": 0, "claims": [], "sources": [], "assistant": name,
                "model_attested": res.model_id, "latency_ms": elapsed()}

    # --- 5 & 6. Verify, then gate. ---
    claims = verify.verify_claims(answer_raw, hits) if do_verify else []
    scored = verify.score(hits, claims) if do_verify else {
        "truth_score": 0, "band": "Not assessed", "flagged": False,
        "flag_reason": "", "signals": {}, "cited": [],
    }

    # --- 7. Re-hydrate. The human sees the real values; the model never did. ---
    answer = redact.strip_placeholders(redact.rehydrate(answer_raw, red.mapping))
    for c in claims:
        c["claim"] = redact.strip_placeholders(
            redact.rehydrate(c["claim"], red.mapping))

    sources = [{"id": h["id"], "doc": h["doc"], "title": h["title"],
                "section": h["section"], "similarity": round(h["similarity"], 3),
                "authority": h["authority"]}
               for h in scored.pop("cited", [])]

    # --- 8. Evidence. ---
    iid = evidence.record(
        user=user, question=red.text, answer=answer, assistant=name,
        provider=provider_name, model_requested=model_id,
        model_attested=res.model_id, attested=res.attested,
        redactions=red.found, sources=sources,
        truth_score=scored["truth_score"], band=scored["band"],
        flagged=scored["flagged"], flag_reason=scored["flag_reason"],
        signals=scored["signals"], claims=claims,
        latency_ms=elapsed(), prompt_tokens=res.prompt_tokens,
        completion_tokens=res.completion_tokens, **ev,
    )

    return {
        "id": iid, "blocked": False, "answer": answer,
        "assistant": name, "provider": provider_name,
        "model_requested": model_id, "model_attested": res.model_id,
        "attested": res.attested,
        "redactions": red.found, "sources": sources, "claims": claims,
        "latency_ms": elapsed(), **scored,
    }
