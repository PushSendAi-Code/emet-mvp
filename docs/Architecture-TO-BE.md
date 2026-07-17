# Emet AI — Auth · Authz · Org · Admin Architecture

> **Status: IMPLEMENTED 2026-07-16.** Every component below now exists in the codebase and
> is covered by an end-to-end test pass (login → role gate → hierarchical policy resolution
> → enforcement → tenancy-stamped evidence). This started as a TO-BE proposal; it is kept as
> the living architecture reference for the identity/authorization layer.

*This layer **extends** the pipeline in [[../ARCHITECTURE-AS-IS|ARCHITECTURE-AS-IS]] — it does
not redesign it. In every diagram, the **original governance/verification core** is drawn in
teal; the **identity + authorization layer added in this change** is drawn in amber with a
dashed border and tagged `NEW`. "NEW" now means "added here", not "not yet built".*

> Index: [[Emet-Architecture-MOC]] · Deep dives: [[Authentication]] · [[Authorization]] ·
> [[Organization-Hierarchy]] · [[Admin-Dashboard]] · Decisions: [[ADR-001-mvp-simple-auth]] ·
> [[ADR-002-hierarchical-policy]]

Legend for every diagram in this vault:

- **Teal, solid** — exists in the codebase today (see [[../ARCHITECTURE-AS-IS|AS-IS]]).
- **Amber, dashed, `NEW`** — proposed here, not built.

The guiding constraint, straight from `README.md`: *"No auth yet. Do not expose this. A
security product on an open URL is a self-refuting artifact."* and *"Governance state is
in-memory (`policy.STATE`); it moves to Postgres the moment a second admin touches it."*
This document is the design for that move.

---

## 1. High-level architecture

Two new planes wrap the existing core: an **Identity plane** (who is this?) in front, and a
**Policy plane** (what may they do?) between identity and the untouched Emet pipeline. The
governance/verification/evidence engine is unchanged — it simply now runs on behalf of an
authenticated, authorized principal instead of an anonymous caller.

```mermaid
flowchart TB
  subgraph SURF["Entry surfaces"]
    UI["Console UI<br/>static/index.html"]
    ADMUI["Admin Dashboard<br/>NEW"]
    EXT["Browser Extension (MV3)"]
    APP["Internal app<br/>OpenAI-compatible client"]
  end

  subgraph IDP["Identity plane — NEW"]
    AUTH["emet/auth<br/>login · logout · JWT · roles"]
    PROV["AuthProvider (interface)<br/>LocalPasswordProvider today<br/>OIDC/SAML later"]
  end

  subgraph AUTHZ["Authorization plane — NEW"]
    PE["Policy Engine<br/>emet/authz/engine.py<br/>deterministic"]
    RES["Effective-policy resolver<br/>Org→Dept→Team→User"]
    ORG[("Org · Dept · Team · User · Policy<br/>Postgres — NEW tables")]
  end

  subgraph CORE["emet/ core — EXISTING, unchanged"]
    PIPE["pipeline.py (3 paths)"]
    POL["policy.py allow-list"]
    GOV["governor.py"]
    RED["redact.py"]
    RAG["retrieval.py"]
    ROUTE["providers/ router"]
    VER["verify.py"]
    EV["evidence.py"]
  end

  DB[("Postgres + pgvector<br/>interactions · claims · reviews · chunks<br/>+ org/user/policy NEW")]

  APP -- "Bearer token" --> AUTH
  UI -- "Bearer token" --> AUTH
  ADMUI -- "Bearer token (admin)" --> AUTH
  EXT -- "Bearer token" --> AUTH
  AUTH --> PROV
  AUTH --> PE
  PE --> RES --> ORG
  PE -- "authorized principal + effective policy" --> PIPE
  ADMUI -- "policy writes" --> PE
  PIPE --> POL & GOV & RED & RAG & ROUTE & VER & EV
  EV --> DB
  RAG --> DB
  ORG --> DB

  classDef new fill:#3b2e0e,stroke:#e8a33d,color:#f4e6c8,stroke-dasharray:5 3;
  classDef exist fill:#0e1420,stroke:#2dd4bf,color:#e8edf5;
  class ADMUI,AUTH,PROV,PE,RES,ORG new;
  class UI,EXT,APP,PIPE,POL,GOV,RED,RAG,ROUTE,VER,EV exist;
```

**Key architectural rule:** the Policy Engine hands the pipeline an already-authorized
principal plus a resolved **effective policy**. The existing `policy.check()` allow-list stays
as a last-line, in-process assertion — it is not removed, it is now *fed* by the engine
instead of by a global in-memory dict. Defence in depth, and a minimal blast radius.

---

## 2. Component diagram

```mermaid
flowchart LR
  subgraph api["app.py — FastAPI"]
    R1["/api/auth/* NEW"]
    R2["/api/admin/* NEW"]
    R3["/v1/chat/completions EXISTING"]
    R4["/api/ask-web · verify-external EXISTING"]
    R5["/api/audit · metrics · overview EXISTING"]
  end

  subgraph auth["emet/auth — NEW"]
    A1["provider.py — AuthProvider ABC<br/>+ LocalPasswordProvider"]
    A2["passwords.py — argon2 hash"]
    A3["tokens.py — JWT issue/verify"]
    A4["deps.py — current_user, require_role"]
    A5["models.py — User"]
  end

  subgraph az["emet/authz — NEW"]
    Z1["engine.py — authorize()"]
    Z2["resolver.py — hierarchy merge"]
    Z3["models.py — Org/Dept/Team/Policy"]
    Z4["admin.py — policy CRUD service"]
  end

  subgraph core["emet/ core — EXISTING"]
    C1["pipeline.py"]
    C2["policy.py"]
    C3["evidence.py"]
  end

  R1 --> A1
  R1 --> A3
  A1 --> A2 & A5
  R3 & R4 --> A4
  A4 --> A3
  A4 --> Z1
  Z1 --> Z2 --> Z3
  R2 --> Z4 --> Z3
  Z1 --> C1
  C1 --> C2 & C3
  R2 --> A5

  classDef new fill:#3b2e0e,stroke:#e8a33d,color:#f4e6c8,stroke-dasharray:5 3;
  classDef exist fill:#0e1420,stroke:#2dd4bf,color:#e8edf5;
  class R1,R2,A1,A2,A3,A4,A5,Z1,Z2,Z3,Z4 new;
  class R3,R4,R5,C1,C2,C3 exist;
```

Full module layout in [§5 Project structure](#5-project-structure-proposed).

---

## 3. Request flow — an authenticated, authorized gateway call

The two amber gates (`authenticate`, `authorize`) are prepended to the **existing** Path A
(`pipeline.run`). Everything from *policy.check* onward is unchanged from
[[../ARCHITECTURE-AS-IS|AS-IS §2]].

```mermaid
flowchart TD
  A["POST /v1/chat/completions<br/>Authorization: Bearer &lt;jwt&gt;"] --> AU{"authenticate<br/>valid, unexpired token? NEW"}
  AU -- no --> AUX["401 · not logged in"]
  AU -- yes --> PR["Principal<br/>user_id · role · org · dept · team NEW"]
  PR --> EP["resolve effective policy<br/>Org→Dept→Team→User NEW"]
  EP --> AZ{"authorize NEW<br/>model allowed? tool allowed?<br/>source allowed? under token limit?"}
  AZ -- no --> AZX["403 · blocked by policy<br/>+ evidence row (org_id, user_id)"]
  AZ -- yes --> B{"policy.check<br/>assistant allowed? EXISTING"}
  B -- no --> BX["blocked · evidence · return"]
  B -- yes --> C["redact → retrieve → generate → verify → score<br/>EXISTING pipeline, unchanged"]
  C --> L["rehydrate · evidence.record (now stamped org_id + user_id) · return"]

  classDef new fill:#3b2e0e,stroke:#e8a33d,color:#f4e6c8,stroke-dasharray:5 3;
  classDef exist fill:#0e1420,stroke:#2dd4bf,color:#e8edf5;
  class AU,PR,EP,AZ,AZX new;
  class B,BX,C,L exist;
```

Two deliberate design points:

1. **Authorization failures are evidence too.** A 403 from the Policy Engine writes an
   append-only interaction row (blocked=true, block_reason=policy) exactly like a
   `policy.check` refusal does today. *A block that isn't logged is a feature; a block that is
   logged is a control.*
2. **The LLM governor is untouched.** It still runs only on the web path
   ([[../ARCHITECTURE-AS-IS|AS-IS §3]]). The new authz engine is **deterministic** access
   control, not meaning-classification — the two are complementary, not a replacement.

---

## 4. Sequence — login, then one authorized request

```mermaid
sequenceDiagram
  actor U as User (browser)
  participant API as app.py
  participant AUTH as emet/auth
  participant PE as Policy Engine
  participant PIPE as pipeline.py (existing)
  participant DB as Postgres

  Note over U,DB: 1 — Login (NEW)
  U->>API: POST /api/auth/login {email, password}
  API->>AUTH: provider.authenticate(creds)
  AUTH->>DB: load User + password hash
  AUTH-->>API: Principal (or 401)
  API->>AUTH: tokens.issue(principal)
  AUTH-->>U: access JWT (+ refresh)

  Note over U,DB: 2 — Authorized request (NEW gates, EXISTING core)
  U->>API: POST /v1/chat/completions (Bearer JWT)
  API->>AUTH: deps.current_user(token)
  AUTH-->>API: Principal
  API->>PE: authorize(principal, model, tools, sources)
  PE->>DB: resolve effective policy (Org→Dept→Team→User)
  alt not permitted / over limit
    PE-->>API: DENY (reason)
    API->>DB: evidence.record(blocked, org_id, user_id)
    API-->>U: 403 + evidence_id
  else permitted
    PE-->>API: ALLOW (effective policy)
    API->>PIPE: run(question, assistant, principal)
    PIPE->>DB: evidence.record(org_id, user_id)
    PIPE-->>U: answer + emet{} block
  end
```

The full auth/authz flow (token lifecycle, refresh, logout, role checks) is in
[[Authentication]]; the resolution algorithm is in [[Authorization]].

---

## 5. Project structure (proposed)

As built (✚ = new file, ✎ = modified existing):

```
emet/
  auth/                        # ✚ identity plane
    __init__.py                #   re-exports Principal, AuthProvider, get_provider
    provider.py                #   ✚ AuthProvider ABC + LocalPasswordProvider + Principal (swap seam)
    passwords.py               #   ✚ pbkdf2_sha256 hashing (stdlib) — swap to argon2 in prod
    tokens.py                  #   ✚ JWT issue/verify (HS256, stdlib), access + refresh
    models.py                  #   ✚ User table
    deps.py                    #   ✚ current_user, optional_user, require_role
    routes.py                  #   ✚ /api/auth/login · logout · refresh · me
  authz/                       # ✚ authorization plane
    __init__.py                #   re-exports authorize, resolve_effective_policy
    models.py                  #   ✚ Organization, Department, Team, Policy
    catalogue.py               #   ✚ grantable capabilities (models/tools/sources/features)
    resolver.py                #   ✚ effective-policy merge (Org→Dept→Team→User), pure/deterministic
    engine.py                  #   ✚ authorize(principal, ...) -> Decision + usage_today()
    service.py                 #   ✚ org/user/policy CRUD — the ONLY writer of that state
    routes.py                  #   ✚ /api/admin/* (admin-gated; writes go THROUGH service)
  seed.py                      # ✚ first-boot bootstrap: org/dept/team + admin, idempotent
  db.py                        # ✎ registers new tables; idempotent ALTER for tenancy columns
  models.py                    # ✎ Interaction gains org_id + user_id (nullable)
  evidence.py                  # ✎ record()/query() accept + filter by org_id / user_id
  pipeline.py                  # ✎ run() takes org_id/user_id, stamps every evidence row
  policy.py                    # ✎ unchanged logic — now the last-line assertion behind authz
  config.py                    # ✎ JWT/TTL/provider/seed settings
  governor.py, redact.py,      #   untouched
  retrieval.py, verify.py …
static/
  index.html                   # ✎ login gate + global Bearer fetch wrapper + Admin link
  admin.html                   # ✚ admin dashboard (Analytics/Users/Org/Policies/Audit)
app.py                         # ✎ mounts auth+admin routers; Bearer deps; authorize() at the gates
```

No new third-party dependency: JWT and password hashing are stdlib (`hmac`, `hashlib`). The
original governance/verification core is untouched in behaviour; it simply now runs for an
authenticated, authorized principal. See [[ADR-001-mvp-simple-auth]] for the swap-later stance.

---

## 6. What this buys, mapped to the AS-IS gaps

| [[../ARCHITECTURE-AS-IS|AS-IS §6]] gap | Closed by |
|---|---|
| Authentication / RBAC — **NOT BUILT** | [[Authentication]] (this doc §1 Identity plane) |
| Multi-tenancy — single logical tenant | `org_id` on every interaction ([[Organization-Hierarchy]]) |
| Governance state in-memory (`policy.STATE`) | Postgres-backed Policy Engine ([[Authorization]]) |
| Decisions distributed, no single engine | deterministic Policy Engine as the front gate ([[Authorization]]) |

Out of scope here (unchanged from AS-IS, deliberately not redesigned): the verifier, the LLM
governor, MCP (still browser automation), and evidence cryptographic integrity.
