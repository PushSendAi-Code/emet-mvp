"""Emet — the trust layer between an organization and any AI assistant.

Two surfaces:

  /v1/chat/completions   OpenAI-compatible. An internal app changes ONE line —
                         its base_url — and every call it makes is now governed,
                         redacted, verified, and on the record. That one-line
                         adoption cost is the whole distribution strategy.

  /api/*                 The console: ask, examine, export, measure.
"""
import logging
import time
from datetime import datetime, timedelta, timezone

from fastapi import Depends, FastAPI, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
log = logging.getLogger("emet")

from emet import authz, db, evidence, pipeline, policy, retrieval, seed
from emet.auth.deps import current_user, optional_user, require_role
from emet.auth.provider import Principal
from emet.auth.routes import router as auth_router
from emet.authz.routes import router as admin_router
from emet.config import CORS_ORIGINS, ROOT, require_safe_secrets
from emet.providers import CATALOGUE

app = FastAPI(title="Emet", version="0.3.0")

# The browser extension calls this from chatgpt.com / claude.ai page contexts.
# Wide-open in development; production sets EMET_CORS_ORIGINS to an explicit allow-list.
# allow_credentials is only safe when origins are not "*"; couple the two so a
# tightened deployment also gets cookie/credentialed CORS correctly.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=CORS_ORIGINS != ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


app.include_router(auth_router)
app.include_router(admin_router)


@app.exception_handler(Exception)
async def unhandled_exception(request: Request, exc: Exception):
    """Last line of defense. An unexpected failure is logged server-side with the
    full trace, but the client gets a clean JSON error — never a stack trace, which
    can leak paths, queries, and secrets to whoever is on the other end."""
    log.exception("unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=500,
        content={"error": {"message": "internal error", "type": "server_error"}},
    )


@app.on_event("startup")
def startup():
    # Fails loud if EMET_ENV=production and any secret is still a dev default.
    require_safe_secrets()
    db.init()
    from sqlalchemy import func, select

    from emet.models import Chunk
    with db.session() as s:
        n = s.execute(select(func.count()).select_from(Chunk)).scalar()
    if not n:
        n = retrieval.ingest()
        print(f"[emet] corpus ingested — {n} chunks")
    seeded = seed.ensure_seed()
    if seeded.get("seeded"):
        print(f"[emet] seeded identity — org/dept/team + admin {seeded['admin']}")
    print(f"[emet] ready — {n} chunks, {len(CATALOGUE)} assistants")


# ---------------------------------------------------------------- console

class AskBody(BaseModel):
    question: str
    assistant: str | None = None
    user: str = "demo@acme.com"


@app.post("/api/ask")
def ask(body: AskBody, principal: Principal = Depends(current_user)):
    if not body.question.strip():
        return {"error": "empty question"}
    az = authz.authorize(principal, model=body.assistant, feature="ask")
    if not az.allowed:
        iid = evidence.record(
            user=principal.email, question=body.question.strip(),
            assistant=body.assistant or "", blocked=True, block_reason=az.reason,
            band="Blocked", flagged=True, flag_reason=az.reason,
            org_id=principal.org_id, user_id=principal.user_id)
        return {"id": iid, "blocked": True, "answer": az.reason, "band": "Blocked",
                "flagged": True, "flag_reason": az.reason, "truth_score": 0,
                "claims": [], "sources": []}
    return pipeline.run(body.question.strip(), assistant=body.assistant,
                        user=principal.email, org_id=principal.org_id,
                        user_id=principal.user_id)


@app.get("/api/assistants")
def assistants(principal: Principal = Depends(current_user)):
    """Assistants visible to this principal = the catalogue's allow-list intersected
    with the principal's effective policy. IT's global block still wins."""
    eff = authz.resolve_effective_policy(principal)
    rows = []
    for a in policy.assistants():
        rows.append({**a, "allowed": a["allowed"] and a["name"] in eff.models})
    return {"assistants": rows,
            "policy": {k: v for k, v in policy.STATE.items() if k != "assistants"},
            "effective": eff.as_dict()}


class PolicyBody(BaseModel):
    assistant: str | None = None
    allowed: bool | None = None
    redact_pii: bool | None = None
    min_truth_score: int | None = None


@app.post("/api/policy")
def set_policy(body: PolicyBody, admin: Principal = Depends(require_role("admin"))):
    """The org-wide IT allow-list (last-line assertion). Admin-only. Fine-grained,
    per-scope policy lives in the Policy Engine (/api/admin/policies)."""
    if body.assistant is not None and body.allowed is not None:
        policy.set_allowed(body.assistant, body.allowed)
    if body.redact_pii is not None:
        policy.STATE["redact_pii"] = body.redact_pii
    if body.min_truth_score is not None:
        policy.STATE["min_truth_score"] = body.min_truth_score
    return assistants(admin)


# ---------------------------------------------------------------- evidence

@app.get("/api/audit")
def audit(days: int = 90, user: str | None = None, model: str | None = None,
          band: str | None = None, flagged: bool | None = None,
          blocked: bool | None = None, redacted_only: bool = False,
          limit: int = Query(200, le=1000),
          principal: Principal = Depends(current_user)):
    """The examiner view.

    "Show me every AI interaction that touched customer data last quarter — which
     models, what was redacted, what was blocked, which answers were flagged
     unsupported, and who reviewed them."

    That question is the sale. This endpoint is the answer. Scoped to the caller's
    organization; an admin sees the whole tenant.
    """
    org_scope = None if principal.is_admin else principal.org_id
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = evidence.query(since=since, user=user, model=model, band=band,
                          flagged=flagged, blocked=blocked,
                          redacted_only=redacted_only, limit=limit,
                          org_id=org_scope)
    return {"count": len(rows), "interactions": rows}


@app.get("/api/audit.csv", response_class=PlainTextResponse)
def audit_csv(days: int = 90, redacted_only: bool = False,
              principal: Principal = Depends(current_user)):
    """Exportable evidence. A record you cannot hand to an auditor is not evidence."""
    import csv
    import io

    az = authz.authorize(principal, feature="export_evidence")
    if not az.allowed:
        return PlainTextResponse(az.reason, status_code=403)
    org_scope = None if principal.is_admin else principal.org_id
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = evidence.query(since=since, redacted_only=redacted_only, limit=1000,
                          org_id=org_scope)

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
def verify_external(body: GovernExternalBody,
                    principal: Principal | None = Depends(optional_user)):
    """The browser-extension path: govern + verify an answer Emet did not generate.

    Uses the employee's own ChatGPT/Claude subscription. No API key. Emet reads the
    conversation off the page and checks it against the approved corpus.

    Auth is OPTIONAL here (MVP): the extension predates the login flow. When a token
    is present the interaction is attributed to the principal's org; otherwise it is
    recorded unattributed. See docs/Authentication.md.
    """
    if not body.question.strip() or not body.answer.strip():
        return {"error": "question and answer are both required"}
    user = principal.email if principal else body.user
    return pipeline.govern_external(body.question.strip(), body.answer.strip(),
                                    source=body.source, user=user)


class WebLoginBody(BaseModel):
    source: str   # "ChatGPT (web)" | "Claude (web)"


@app.post("/api/web-login")
def web_login(body: WebLoginBody):
    """Open a browser so the user signs into their ChatGPT/Claude session once.
    Runs in a background thread; the header dot polls /api/web-status."""
    import threading

    from emet import browser
    src = body.source
    if src not in browser.SITES:
        return {"error": f"unknown source: {src}"}
    if browser.WEB_STATUS.get(src) == "connecting":
        return {"status": "connecting"}
    threading.Thread(target=browser.login, args=(src,), daemon=True).start()
    return {"status": "connecting"}


@app.get("/api/web-status")
def web_status():
    from emet import browser
    return {"sources": {s: browser.status(s) for s in browser.SITES}}


class AskWebBody(BaseModel):
    question: str
    source: str = "ChatGPT (web)"   # or "Claude (web)"
    user: str = "demo@acme.com"


@app.post("/api/ask-web")
def ask_web(body: AskWebBody, principal: Principal = Depends(current_user)):
    """Govern -> drive ChatGPT/Claude in a logged-in browser (no API key) -> verify.

    DEMO path (browser automation; see emet/browser.py). First call opens a real
    browser window — log into ChatGPT/Claude once and the session is remembered.
    Requires the 'web_automation' feature and the matching 'web:*' tool grant.
    """
    if not body.question.strip():
        return {"error": "empty question"}
    tool = "web:Claude" if "Claude" in body.source else "web:ChatGPT"
    az = authz.authorize(principal, feature="web_automation", tool=tool)
    if not az.allowed:
        iid = evidence.record(
            user=principal.email, question=body.question.strip(),
            assistant=body.source, provider="governed", blocked=True,
            block_reason=az.reason, band="Blocked", flagged=True,
            flag_reason=az.reason, org_id=principal.org_id, user_id=principal.user_id)
        return {"id": iid, "blocked": True, "answer": az.reason, "band": "Blocked",
                "source": body.source, "claims": [], "sources": [], "redactions": []}
    return pipeline.ask_via_web(body.question.strip(), source=body.source,
                                user=principal.email)


@app.get("/api/overview")
def api_overview(days: int = 30, principal: Principal = Depends(current_user)):
    """Aggregate stats for the governance dashboard. Requires login."""
    return evidence.overview(days=days)


@app.get("/api/metrics")
def metrics(days: int = 30, threshold: float = 0.05,
            principal: Principal = Depends(current_user)):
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
def review(body: ReviewBody, principal: Principal = Depends(current_user)):
    """Human oversight. ISO 42001 A.8.4 — the first evidence an auditor requests.
    The reviewer of record is the authenticated principal, not a free-text field."""
    rid = evidence.review(body.interaction_id, principal.email, body.decision,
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
def chat_completions(body: ChatCompletionBody,
                     principal: Principal = Depends(current_user)):
    """OpenAI-compatible. Point any internal app's base_url here and it is governed.

    Now behind auth: the caller presents a Bearer token, and the Policy Engine
    authorizes the requested model + daily limits BEFORE the request reaches the
    pipeline. A policy denial is written to the evidence log, stamped with the
    principal's org — a refusal that isn't logged is not a control.
    """
    question = next((m.content for m in reversed(body.messages)
                     if m.role == "user"), "")
    if not question.strip():
        return {"error": {"message": "no user message", "type": "invalid_request"}}

    az = authz.authorize(principal, model=body.model, feature="ask")
    if not az.allowed:
        iid = evidence.record(
            user=principal.email, question=question.strip(), assistant=body.model,
            blocked=True, block_reason=az.reason, band="Blocked", flagged=True,
            flag_reason=az.reason, org_id=principal.org_id, user_id=principal.user_id,
            signals={"authz": az.effective.as_dict()})
        return {
            "id": f"emet-{iid}", "object": "chat.completion",
            "created": int(time.time()), "model": body.model,
            "choices": [{"index": 0, "finish_reason": "content_filter",
                         "message": {"role": "assistant", "content": az.reason}}],
            "emet": {"evidence_id": iid, "band": "Blocked", "blocked": True,
                     "flag_reason": az.reason},
        }

    r = pipeline.run(question.strip(), assistant=body.model,
                     user=principal.email, do_verify=body.emet_verify,
                     org_id=principal.org_id, user_id=principal.user_id)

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
    """Liveness + dependency readiness. A platform health probe hits this; a 503
    means 'do not route traffic here yet' rather than a silent half-broken boot.

    Checks the two hard dependencies: Postgres (the evidence store — the product is
    nothing without it) and the embedding backend (retrieval fails closed without it).
    """
    from fastapi.responses import JSONResponse
    from sqlalchemy import text

    checks = {"db": False, "embeddings": False}
    try:
        with db.session() as s:
            s.execute(text("SELECT 1"))
        checks["db"] = True
    except Exception as e:  # noqa: BLE001 — report, don't crash the probe
        checks["db_error"] = str(e)[:200]
    try:
        retrieval.embed(["health probe"])
        checks["embeddings"] = True
    except Exception as e:  # noqa: BLE001
        checks["embeddings_error"] = str(e)[:200]

    ok = checks["db"] and checks["embeddings"]
    return JSONResponse({"ok": ok, "checks": checks},
                        status_code=200 if ok else 503)


# ---------------------------------------------------------------- console UI

app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")


@app.get("/admin")
def admin_console():
    """The admin dashboard. The page itself is public HTML; every /api/admin/* call
    it makes is admin-gated server-side, so a non-admin who opens it sees only 403s."""
    return FileResponse(ROOT / "static" / "admin.html")
