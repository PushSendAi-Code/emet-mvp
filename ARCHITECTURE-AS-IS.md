# Emet AI — As-Is Architecture

*What existed in the codebase as of 2026-07-15. No redesign, no optimization. Where a
component from the target spec was not implemented, it is marked **NOT BUILT** or
**ASSUMPTION** rather than drawn as if it exists.*

> **Update 2026-07-16:** the identity + authorization layer has since been **built** —
> authentication, an Org→Dept→Team→User policy engine, multi-tenancy, and an admin dashboard.
> This document still describes the *governance/verification core*, which is unchanged. For the
> added layer see [[docs/Emet-Architecture-MOC|docs/Emet-Architecture-MOC]] and
> [[docs/Architecture-TO-BE|docs/Architecture-TO-BE]]. The §6 rows below are annotated where the
> status has since changed.

---

## 1. Component map

```mermaid
flowchart TB
  subgraph SURF["Entry surfaces"]
    UI["Console UI<br/>static/index.html<br/>Dashboard·Chat·Ask·Evidence·Measure·Policy"]
    EXT["Browser Extension (MV3)<br/>extension/<br/>runs on chatgpt.com · claude.ai"]
    APP["Any internal app<br/>OpenAI-compatible client"]
  end

  subgraph API["FastAPI — app.py (no auth)"]
    GW["POST /v1/chat/completions"]
    AW["POST /api/ask-web"]
    VE["POST /api/verify-external"]
    ADM["GET /api/audit · metrics · overview<br/>POST /api/policy · review"]
  end

  subgraph CORE["emet/ package"]
    PIPE["pipeline.py<br/>orchestrates the 3 paths"]
    POL["policy.py<br/>allow-list + thresholds (deterministic)"]
    GOV["governor.py<br/>regex precheck + LLM classify"]
    RED["redact.py<br/>Presidio anonymize/rehydrate"]
    RAG["retrieval.py<br/>pgvector cosine search"]
    ROUTE["providers/<br/>model router (no fallback)"]
    VER["verify.py<br/>split → verdicts → gate → score"]
    EV["evidence.py<br/>record · query · rates"]
    BR["browser.py<br/>Playwright automation"]
  end

  subgraph EXTSVC["External / local models"]
    NV["NVIDIA NIM<br/>governor 8B · verifier GPT-OSS 120B"]
    GEM["Google Gemini"]
    OL["Ollama (local)<br/>embeddings + Qwen private"]
    OAI["OpenAI*  (needs key)"]
    WEB["ChatGPT / Claude web<br/>via browser session"]
  end

  DB[("Postgres + pgvector<br/>interactions · claims · reviews · chunks")]

  APP --> GW
  UI --> GW & AW & ADM
  EXT --> VE
  GW & AW & VE --> PIPE
  ADM --> EV

  PIPE --> POL & GOV & RED & RAG & ROUTE & VER & EV & BR
  GOV --> NV
  ROUTE --> NV & GEM & OL & OAI
  VER --> NV
  RED -. no model .-> RED
  RAG --> OL
  BR --> WEB
  EV --> DB
  RAG --> DB
```

---

## 2. Path A — API gateway (`pipeline.run`)

Emet **generates** the answer with a governed model. This is the OpenAI-compatible path.

```mermaid
flowchart TD
  A["/v1/chat/completions<br/>(assistant name + messages)"] --> B{"policy.check<br/>assistant allowed?"}
  B -- no --> BX["blocked · evidence · return"]
  B -- yes --> C{"redact_pii on?"}
  C -- yes --> D["redact.py (Presidio)<br/>strip identifiers"]
  C -- no --> E
  D --> E["retrieval.search (pgvector)"]
  E --> F{"is_out_of_scope?<br/>sim < floor 0.60"}
  F -- yes --> FX["No source · evidence · return"]
  F -- no --> G["generate via providers/ router"]
  G --> H{"INSUFFICIENT_SOURCES?"}
  H -- yes --> HX["declined · evidence · return"]
  H -- no --> I["verify.verify_claims<br/>split (code) + verdicts (LLM)"]
  I --> J["verify.score<br/>gate + band + trust score"]
  J --> K{"policy: citations required?<br/>score >= min?"}
  K --> L["rehydrate PII · evidence.record · return"]

  style I fill:#0e3b34,stroke:#2dd4bf
  style J fill:#0e3b34,stroke:#2dd4bf
```

**Note:** the **LLM governor is NOT in this path.** Governance here = `policy.check`
(deterministic allow-list + thresholds) + Presidio redaction + the out-of-scope floor.

---

## 3. Path B — Web automation (`pipeline.ask_via_web`)

The founder's "govern the request, then drive ChatGPT/Claude" flow. This is the **only** path
that runs the LLM governor.

```mermaid
flowchart TD
  A["/api/ask-web<br/>(question + source)"] --> G["governor.govern_request<br/>1. regex precheck (injection/exfil)<br/>2. Llama-3.1-8B classify"]
  G --> D{"decision"}
  D -- block --> BX["blocked · evidence · return"]
  D -- private_only --> P["pipeline.run<br/>on Qwen (local, self-hosted)<br/>→ ChatGPT never touched"]
  D -- "redact / allow" --> R["redact.py (Presidio)<br/>identifiers stripped BEFORE send"]
  R --> W["browser.py (Playwright)<br/>drive logged-in ChatGPT/Claude"]
  W --> RH["rehydrate answer locally"]
  RH --> RAG["retrieval.search"]
  RAG --> OOS{"out of scope?"}
  OOS -- yes --> OX["No source (governed, not verifiable)<br/>evidence · return"]
  OOS -- no --> V["verify.verify_claims + score"]
  V --> EVR["evidence.record · return"]

  style G fill:#3b2e0e,stroke:#e8a33d
  style W fill:#3b1414,stroke:#f4635e
```

**Note:** the ChatGPT/Claude call is **browser automation (Playwright)**, not MCP or WebMCP.
Marked red because it is the demo-grade / fragile part (per `emet/browser.py` header).

---

## 4. Path C — Extension / verify-external (`pipeline.govern_external`)

Emet **verifies an answer it did not generate** — the answer came from the user's own
ChatGPT/Claude session via the browser extension.

```mermaid
flowchart TD
  A["/api/verify-external<br/>(question + answer + source)"] --> R["redact.py<br/>detect PII (to WARN + log; can't un-send)"]
  R --> RAG["retrieval.search"]
  RAG --> OOS{"out of scope?"}
  OOS -- yes --> OX["No source (governed, not verifiable)<br/>evidence · return"]
  OOS -- no --> V["verify.verify_claims + score (gate)"]
  V --> EVR["evidence.record · return"]

  style V fill:#0e3b34,stroke:#2dd4bf
```

**Note:** governance here is **detective, not preventive** — the prompt already reached ChatGPT,
so redaction only records the exposure; it cannot stop it.

---

## 5. Evidence / data model (high level)

```mermaid
erDiagram
  INTERACTION ||--o{ CLAIM : "decomposed into"
  INTERACTION ||--o{ REVIEW : "human oversight (append)"
  CHUNK }o--o{ INTERACTION : "retrieved as sources (by id, in JSON)"

  INTERACTION {
    ts_user_question_answer string
    assistant_provider string
    model_requested_vs_attested string
    blocked_redactions_sources json
    truth_score_band_flagged mixed
  }
  CLAIM { idx text verdict source_ids }
  REVIEW { reviewer decision note }
  CHUNK { doc title section embedding }
```

Append-only in practice (records inserted; human judgement added as a new `REVIEW`, never an
edit). **No cryptographic integrity layer (hash-chain / signed exports) exists yet.**

---

## 6. Spec concept → as-is status

| Target-spec concept | As-is status | Where |
|---|---|---|
| **Request flow** | ✅ built — 3 distinct paths (A/B/C) | `pipeline.py`, `app.py` |
| **Governance / Policy layer** | 🟡 partial — deterministic allow-list + thresholds everywhere; **LLM governor only on Path B** | `policy.py`, `governor.py` |
| **Decision layer** | 🟡 no single engine — decisions are **distributed** across `policy.check`, `governor`, `is_out_of_scope`, and the response gate | multiple |
| **RAG / Knowledge** | ✅ built — one local corpus, nomic-embed, pgvector, relevance floor 0.60. **No external connectors** (SharePoint/Drive/etc.) | `retrieval.py` |
| **Model routing** | ✅ built — NVIDIA/Gemini/Ollama/OpenAI; records model that actually ran; **no silent fallback (by design)** | `providers/` |
| **MCP / WebMCP** | ❌ **NOT BUILT** — external answers come via **Playwright browser automation**, not MCP or WebMCP | `browser.py` |
| **Verification** | ✅ built — deterministic split + LLM verdicts + hard gate. Measured: ~87% precision (n=16) | `verify.py`, `eval_verifier.py` |
| **Evidence** | ✅ built — append-only, examiner query, CSV export. **No integrity/hash-chain layer** | `evidence.py`, `models.py` |
| **Audit logging** | ✅ built — same store as evidence; every path (incl. blocked) recorded | `evidence.py` |
| **Trust scoring** | 🟡 built but **uncalibrated** — 0–100 + bands; bands are the intended headline | `verify.score` |
| **Risk scoring** | ❌ **NOT a separate engine** — governor emits a `classification` + `risks[]` (risk-adjacent), but there is no dedicated risk score | `governor.py` |
| **Authentication / RBAC / multi-tenancy** | ✅ **BUILT 2026-07-16** — JWT auth + Admin/User roles; deterministic Org→Dept→Team→User policy engine; `org_id` tenant boundary on every interaction. See [[docs/Authentication]], [[docs/Authorization]], [[docs/Organization-Hierarchy]] | `emet/auth/`, `emet/authz/` |
| **Admin console** | ✅ **BUILT 2026-07-16** — manage users, hierarchy, and policy at `/admin`, all through the Policy Engine | `static/admin.html`, [[docs/Admin-Dashboard]] |
| **Evidence integrity (tamper-evidence)** | ❌ **NOT BUILT** | — |

Legend: ✅ built · 🟡 partial / differs from spec · ❌ not built

---

## 7. Things I want confirmed (my interpretation, flag if wrong)

1. I'm treating the **governor as web-path-only** on purpose — that's how the code is. The API
   gateway path does *not* run the LLM governor today. (Correct me if you intended it everywhere.)
2. I'm calling the ChatGPT/Claude transport **browser automation**, not WebMCP/MCP, because that
   is what `browser.py` actually does. No MCP client or server exists in the repo.
3. "Trust" ≙ the verifier's score/band. "Risk" has **no dedicated implementation** — I did not
   invent one.
4. The **decision-making is distributed**, not a single "Decision Engine." I mapped it to the
   four real checkpoints rather than drawing a component that doesn't exist.
```
