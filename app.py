"""Emet — the trust layer between an organization and any AI assistant.

Two surfaces:

  /v1/chat/completions   OpenAI-compatible. An internal app changes ONE line —
                         its base_url — and every call it makes is now governed,
                         redacted, verified, and on the record. That one-line
                         adoption cost is the whole distribution strategy.

  /api/*                 The console: ask, examine, export, measure.
"""
import time
from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from emet import db, evidence, pipeline, policy, retrieval
from emet.config import ROOT
from emet.providers import CATALOGUE

app = FastAPI(title="Emet", version="0.2.0")

# The browser extension calls this from chatgpt.com / claude.ai page contexts.
# Wide-open for the MVP; a real deployment scopes this to the extension origin.
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    db.init()
    from sqlalchemy import func, select

    from emet.models import Chunk
    with db.session() as s:
        n = s.execute(select(func.count()).select_from(Chunk)).scalar()
    if not n:
        n = retrieval.ingest()
        print(f"[emet] corpus ingested — {n} chunks")
    print(f"[emet] ready — {n} chunks, {len(CATALOGUE)} assistants")


# ---------------------------------------------------------------- console

class AskBody(BaseModel):
    question: str
    assistant: str | None = None
    user: str = "demo@acme.com"


@app.post("/api/ask")
def ask(body: AskBody):
    if not body.question.strip():
        return {"error": "empty question"}
    return pipeline.run(body.question.strip(), assistant=body.assistant,
                        user=body.user)


@app.get("/api/assistants")
def assistants():
    return {"assistants": policy.assistants(), "policy": {
        k: v for k, v in policy.STATE.items() if k != "assistants"}}


class PolicyBody(BaseModel):
    assistant: str | None = None
    allowed: bool | None = None
    redact_pii: bool | None = None
    min_truth_score: int | None = None


@app.post("/api/policy")
def set_policy(body: PolicyBody):
    if body.assistant is not None and body.allowed is not None:
        policy.set_allowed(body.assistant, body.allowed)
    if body.redact_pii is not None:
        policy.STATE["redact_pii"] = body.redact_pii
    if body.min_truth_score is not None:
        policy.STATE["min_truth_score"] = body.min_truth_score
    return assistants()


# ---------------------------------------------------------------- evidence

@app.get("/api/audit")
def audit(days: int = 90, user: str | None = None, model: str | None = None,
          band: str | None = None, flagged: bool | None = None,
          blocked: bool | None = None, redacted_only: bool = False,
          limit: int = Query(200, le=1000)):
    """The examiner view.

    "Show me every AI interaction that touched customer data last quarter — which
     models, what was redacted, what was blocked, which answers were flagged
     unsupported, and who reviewed them."

    That question is the sale. This endpoint is the answer.
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = evidence.query(since=since, user=user, model=model, band=band,
                          flagged=flagged, blocked=blocked,
                          redacted_only=redacted_only, limit=limit)
    return {"count": len(rows), "interactions": rows}


@app.get("/api/audit.csv", response_class=PlainTextResponse)
def audit_csv(days: int = 90, redacted_only: bool = False):
    """Exportable evidence. A record you cannot hand to an auditor is not evidence."""
    import csv
    import io

    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = evidence.query(since=since, redacted_only=redacted_only, limit=1000)

    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "timestamp", "user", "assistant", "provider",
                "model_requested", "model_attested", "version_matched",
                "question", "band", "truth_score", "flagged", "flag_reason",
                "blocked", "block_reason", "pii_redacted", "sources",
                "claims_total", "claims_unsupported", "latency_ms"])
    for r in rows:
        unsupported = sum(1 for c in r["claims"] if c["verdict"] == "UNSUPPORTED")
        w.writerow([
            r["id"], r["ts"], r["user"], r["assistant"], r["provider"],
            r["model_requested"], r["model_attested"], r["attested"],
            r["question"], r["band"], r["truth_score"], r["flagged"],
            r["flag_reason"], r["blocked"], r["block_reason"],
            "; ".join(f'{x["entity"]}x{x["count"]}' for x in r["redactions"]),
            "; ".join(s["doc"] for s in r["sources"]),
            len(r["claims"]), unsupported, r["latency_ms"],
        ])
    return buf.getvalue()


class GovernExternalBody(BaseModel):
    question: str
    answer: str
    source: str = "ChatGPT (web)"   # or "Claude (web)"
    user: str = "extension-user"


@app.post("/api/verify-external")
def verify_external(body: GovernExternalBody):
    """The browser-extension path: govern + verify an answer Emet did not generate.

    Uses the employee's own ChatGPT/Claude subscription. No API key. Emet reads the
    conversation off the page and checks it against the approved corpus.
    """
    if not body.question.strip() or not body.answer.strip():
        return {"error": "question and answer are both required"}
    return pipeline.govern_external(body.question.strip(), body.answer.strip(),
                                    source=body.source, user=body.user)


class AskWebBody(BaseModel):
    question: str
    source: str = "ChatGPT (web)"   # or "Claude (web)"
    user: str = "demo@acme.com"


@app.post("/api/ask-web")
def ask_web(body: AskWebBody):
    """Govern -> drive ChatGPT/Claude in a logged-in browser (no API key) -> verify.

    DEMO path (browser automation; see emet/browser.py). First call opens a real
    browser window — log into ChatGPT/Claude once and the session is remembered.
    """
    if not body.question.strip():
        return {"error": "empty question"}
    return pipeline.ask_via_web(body.question.strip(), source=body.source,
                                user=body.user)


@app.get("/api/overview")
def api_overview(days: int = 30):
    """Aggregate stats for the admin dashboard."""
    return evidence.overview(days=days)


@app.get("/api/metrics")
def metrics(days: int = 30, threshold: float = 0.05):
    """The measured confabulation rate.

    NIST AI 600-1 asks organizations to "measure and monitor confabulation rates,
    set acceptable error thresholds." This is that artifact — and it is the one
    thing no competitor in the governance lane can produce, because none of them
    check whether the answer was entailed by the source.
    """
    return evidence.confabulation_rate(days=days, threshold=threshold)


class ReviewBody(BaseModel):
    interaction_id: int
    reviewer: str
    decision: str  # accepted | overridden | escalated
    note: str = ""


@app.post("/api/review")
def review(body: ReviewBody):
    """Human oversight. ISO 42001 A.8.4 — the first evidence an auditor requests."""
    rid = evidence.review(body.interaction_id, body.reviewer, body.decision,
                          body.note)
    return {"review_id": rid}


# ---------------------------------------------------------------- gateway

class Message(BaseModel):
    role: str
    content: str


class ChatCompletionBody(BaseModel):
    model: str                      # an Emet assistant name, e.g. "Llama 3.1 70B"
    messages: list[Message]
    user: str | None = None
    emet_verify: bool = True


@app.post("/v1/chat/completions")
def chat_completions(body: ChatCompletionBody):
    """OpenAI-compatible. Point any internal app's base_url here and it is governed.

    The response is a normal chat completion, plus an `emet` block carrying the
    band, the per-claim verdicts, the sources, what was redacted, and the id of the
    evidence row. Existing clients ignore the extra key; ours reads it.
    """
    question = next((m.content for m in reversed(body.messages)
                     if m.role == "user"), "")
    if not question.strip():
        return {"error": {"message": "no user message", "type": "invalid_request"}}

    r = pipeline.run(question.strip(), assistant=body.model,
                     user=body.user or "gateway", do_verify=body.emet_verify)

    finish = "content_filter" if r.get("blocked") else "stop"
    return {
        "id": f"emet-{r['id']}",
        "object": "chat.completion",
        "created": int(time.time()),
        # The model that ACTUALLY ran, not the label that was asked for.
        "model": r.get("model_attested") or body.model,
        "choices": [{
            "index": 0,
            "message": {"role": "assistant", "content": r["answer"]},
            "finish_reason": finish,
        }],
        "emet": {
            "evidence_id": r["id"],
            "band": r.get("band"),
            "truth_score": r.get("truth_score"),
            "flagged": r.get("flagged"),
            "flag_reason": r.get("flag_reason"),
            "blocked": r.get("blocked"),
            "assistant": r.get("assistant"),
            "model_requested": r.get("model_requested"),
            "model_attested": r.get("model_attested"),
            "version_matched": r.get("attested"),
            "redactions": r.get("redactions", []),
            "sources": r.get("sources", []),
            "claims": r.get("claims", []),
            "latency_ms": r.get("latency_ms"),
        },
    }


@app.get("/health")
def health():
    return {"ok": True}


# ---------------------------------------------------------------- console UI

app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")
