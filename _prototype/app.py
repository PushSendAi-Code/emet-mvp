"""Emet AI — MVP trust layer. Serves the extension UI + admin console over a real RAG pipeline."""
import time

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from emet import policy, verify
from emet.config import ROOT
from emet.llm import RateLimited
from emet.rag import Index

app = FastAPI(title="Emet AI")
index = Index()


@app.on_event("startup")
def startup():
    index.build()
    print(f"[emet] index ready — {len(index.chunks)} chunks from {ROOT / 'corpus'}")


class AskBody(BaseModel):
    question: str
    assistant: str | None = None


@app.post("/api/ask")
def ask(body: AskBody):
    t0 = time.time()
    question = body.question.strip()
    if not question:
        return {"error": "empty question"}

    # --- Policy & compliance gateway ---
    name, model_id = policy.active_model(body.assistant)
    if not model_id:
        return {
            "blocked_at_gateway": True,
            "answer": f"'{body.assistant}' is not an IT-approved assistant. Request blocked.",
            "model": body.assistant, "truth_score": 0, "sources": [], "claims": [],
        }

    redactions = []
    if policy.STATE["redact_pii"]:
        question, redactions = policy.redact(question)

    try:
        result = verify.run(question, index, {
            "model": name,
            "min_truth_score": policy.STATE["min_truth_score"],
            "require_citations": policy.STATE["require_citations"],
        })
    except RateLimited as e:
        # A shared demo link on the free tier will hit this. Say so plainly rather than
        # returning a 500 that looks like the product is broken.
        return {
            "question": question, "answer": str(e), "truth_score": 0, "flagged": True,
            "flag_reason": "Upstream rate limit — not a verification failure.",
            "signals": {}, "claims": [], "sources": [], "rate_limited": True,
            "policy": {"blocked": True, "reason": "Could not reach the model provider."},
            "model": name, "latency_ms": int((time.time() - t0) * 1000),
        }
    result["redactions"] = redactions
    result["latency_ms"] = int((time.time() - t0) * 1000)

    policy.log({
        "question": question[:60],
        "score": result["truth_score"],
        "model": name,
        "blocked": result["policy"]["blocked"],
    })
    return result


@app.get("/api/policy")
def get_policy():
    return {**policy.STATE, "audit": policy.AUDIT}


class PolicyBody(BaseModel):
    min_truth_score: int | None = None
    require_citations: bool | None = None
    redact_pii: bool | None = None
    assistant: str | None = None
    allowed: bool | None = None


@app.post("/api/policy")
def set_policy(body: PolicyBody):
    if body.min_truth_score is not None:
        policy.STATE["min_truth_score"] = body.min_truth_score
    if body.require_citations is not None:
        policy.STATE["require_citations"] = body.require_citations
    if body.redact_pii is not None:
        policy.STATE["redact_pii"] = body.redact_pii
    if body.assistant is not None and body.allowed is not None:
        for a in policy.STATE["assistants"]:
            if a["name"] == body.assistant:
                a["allowed"] = body.allowed
    return {**policy.STATE, "audit": policy.AUDIT}


@app.get("/api/corpus")
def corpus():
    docs = {}
    for c in index.chunks:
        docs.setdefault(c["doc"], {"title": c["title"], "chunks": 0, "authority": c["authority"]})
        docs[c["doc"]]["chunks"] += 1
    return {"documents": docs, "total_chunks": len(index.chunks)}


app.mount("/static", StaticFiles(directory=ROOT / "static"), name="static")


@app.get("/")
def home():
    return FileResponse(ROOT / "static" / "index.html")
