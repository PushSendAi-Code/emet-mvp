# Emet AI — Principal Architecture Review

*Reviewed as a design review, not a feature sign-off. Grounded in what is actually built
(`emet/`, the verifier eval, the governor, the evidence log) and in the decisions already
made in `RESEARCH-SUMMARY.md`. Opinionated on purpose.*

---

## 0. The critique that outranks all the others

**This is a $50M platform specification for a company with eight people and zero paying
customers.** As an architecture, it is competent. As a *plan*, it is the single biggest risk
in the document, and a principal architect who let it through without saying so would be
failing you.

The spec designs for "millions of requests/day," "multi-region," "Fortune 500 multi-tenancy,"
SCIM, Kafka, and four independent services — before one design partner has said "yes, I'll
pay for a measured confabulation rate," which `RESEARCH-SUMMARY.md` flags as the **unvalidated,
load-bearing assumption of the entire company.**

Every hour spent on Kafka backpressure or multi-region DR is an hour not spent finding out
whether the moat is real. The correct architecture for *right now* is **90% of this spec
deliberately deferred**, and a ruthless focus on the ~15% that is the moat. The rest of this
document is organized to make that cut explicit.

The good news: the spec's *instincts* are almost all correct. The four-layer separation, "AI
only where deterministic logic can't," "every action produces evidence" — these are right.
The error is treating them as a build list instead of a north star.

---

## 1. The organizing principle: moat vs. commodity

Every subsystem is one of three things. Sort ruthlessly, because the whole strategy is here.

| Emet's MOAT — build, own, obsess | Commodity — buy / open-source | Table stakes — thin, boring, buy the hard parts |
|---|---|---|
| Verification engine (claim-level entailment + gate) | Identity / SSO / SCIM | Rate limits, budgets |
| Evidence engine (append-only, tamper-evident, exportable) | Policy **evaluator** (OPA/Cedar) | Caching |
| Trust & Risk scoring (calibrated) | Model routing (LiteLLM) | Queues |
| The **decision engine** that wires deterministic checks | Vector DB (pgvector) | Observability plumbing |
| Governance **semantics** (what the policies mean) | PII (Presidio), injection (Prompt/Llama Guard) | RAG connectors |
| The confabulation-rate artifact | Workflow engine (Temporal), OTel, Kafka, Redis | Dashboards (Grafana) |

**If a subsystem is in column 2 or 3 and you are building it from scratch, stop.** The moat is
narrow and deep. Everything else is undifferentiated heavy lifting that a competitor with more
engineers will out-build, and that a security buyer would rather you *didn't* hand-roll anyway.

---

## 2. Runtime flow — critique and corrected version

The proposed flow is mostly right but has **three real architectural errors** and two omissions.

**Error 1 — Audit as a terminal step.** The flow ends with "Audit Logger → Final Response."
This is wrong and it is the most important error in the document. **Evidence is not a final
stage; it is a side effect emitted at every step.** If audit runs only at the end, a request
that is blocked at policy, or crashes mid-tool-call, produces no record — and *the blocked and
failed requests are the most important evidence Emet has.* The audit log must be written
incrementally, append-only, as each stage completes. (This is already how `emet/evidence.py`
records blocked/refused paths — do not regress it into a terminal logger.)

**Error 2 — One verification stage for two different problems.** "WebMCP Execution →
Verification" treats an *action* and an *answer* identically. They are not. An **answer** is
verified *after* generation ("is this grounded?"). An **action** (write to Jira, send the wire)
must be authorized *before* execution ("is this allowed, who authorized it, is it reversible?").
A post-hoc verification of a side-effecting tool call is useless — the wire already went. You
need **`authorize_action` pre-execution** and **`verify_claim` post-generation** as distinct
gates, not one box.

**Error 3 — PII redaction is invisible in the flow.** Redaction must happen before *any*
egress — before external RAG, before the model, before any tool. It is not shown, which means
it is not being treated as the load-bearing boundary it is.

**Omission 1 — No response gate.** After verification there must be a deterministic gate that
combines trust score, risk score, and policy thresholds into block / allow / flag-for-review.
This exists in code (`verify.score`'s gate) but is missing from the flow.

**Omission 2 — Permission-aware cache.** A cache check belongs near the front (huge cost/latency
win — enterprise questions repeat), but it must be **keyed by identity + permissions**, or you
serve user A's answer to user B and leak data. A naive cache is a security incident.

### Corrected flow

```
Request
  ├─ Authenticate            (buy: WorkOS / Keycloak)
  ├─ Authorize + Policy       (buy evaluator: Cedar/OPA · own the policy semantics)  ── deterministic
  ├─ Permission-aware cache?  → hit: return cached evidence
  ├─ Decision Engine          (deterministic: does this need RAG? external model? tools? approval?)
  ├─ Redact / classify        (Presidio + governor — ONLY here does AI enter, and only if needed)
  │      └─ block | private_only(local) | redact | allow
  ├─ Retrieve (if needed)     (pgvector, permission-filtered)
  ├─ Route model              (LiteLLM · attestation wrapper = OURS)
  ├─ Execute:
  │      ├─ answer  → generate → VERIFY (post-hoc)          ← moat
  │      └─ action  → AUTHORIZE (pre-exec) → MCP tool → verify result   ← moat
  ├─ Response gate            (trust × risk × policy → allow/flag/block)  ── deterministic
  └─ Evidence emitted at EVERY step above, append-only, tamper-evident   ← moat
```

Note where AI appears: **only** in classification (governor), generation (someone else's model),
and verification. Everything else is deterministic. That is the correct ratio.

---

## 3. Build / Buy / Open-source — the decisions that matter

*ADR-compressed. For each: decision, why, and the trap.*

### Identity, SSO, SCIM — **BUY. Never build.**
WorkOS (seed-friendly, enterprise SSO+SCIM as an API) or Keycloak (self-host, free, heavier, and
the right answer for on-prem/air-gapped bank deployments). Building identity is how startups die
slowly. **Trap:** don't let "we need custom RBAC" become "we built an IdP." You need custom
*policy*, not custom *identity*.

### Policy evaluator — **OPEN SOURCE (Cedar, or OPA/Rego). Build the semantics, not the engine.**
This is the most important build/buy call in the document, and I'd push **Cedar** (AWS, open
source) over hand-rolled logic *specifically because Emet is a trust product*. Cedar policies are
**formally analyzable** — you can prove properties about them ("no policy permits Restricted data
to an external model"). For a product whose whole pitch is explainable, auditable governance,
using an evaluator whose decisions are provable and reviewable is strategically aligned, not just
convenient. OPA/Rego is the alternative (bigger ecosystem, less formal). **Build:** the policy
*content*, the data-classification model, the org/dept/user scoping. **Buy:** the evaluation
engine. **Trap:** hand-rolling policy evaluation means every policy change is a code deploy and
no customer can audit your logic.

### Model routing / fallback — **OPEN SOURCE (LiteLLM). Replace the custom `providers/`.**
We hand-wrote `emet/providers/`. It works, but LiteLLM covers 100+ providers, fallback chains,
cost tracking, and streaming, and it is maintained by people whose only job is chasing provider
API changes. **Keep our thin attestation wrapper** (the `model_attested` capture — that is
ours and it is the audit-critical part LiteLLM won't do for you). **Migrate the rest.** This is
a genuine "you built the commodity, buy it back" moment.

### PII — **KEEP Presidio.** Already the right call. Don't build NER.

### Prompt injection / jailbreak — **OPEN SOURCE models + our deterministic floor.**
Meta Prompt Guard / Llama Guard (open, free) for classification; keep the deterministic regex
precheck we built (`governor._precheck`) as the instant floor. **Do not train your own
classifier** — it is a research programme, not a feature, and the eval burden is enormous.
Lakera is the commercial option if you want it managed.

### Vector DB — **KEEP pgvector.** One database for evidence + embeddings. Adding Pinecone/Weaviate
buys nothing at your scale and adds an ops dependency. Revisit only past ~10M chunks.

### RAG connectors (SharePoint, Confluence, Drive…) — **BUY / integrate, build almost none.**
Connectors are a bottomless maintenance sink and pure commodity. Use existing ingestion
(Airbyte, unstructured.io, or the vendor SDKs) and, critically, **inherit source permissions** —
the hard part is permission-aware retrieval, not the connector. **Build:** the permission-mapping
layer. **Buy:** the pipes. **Trap:** "we support 12 sources" becomes 12 breaking integrations you
maintain forever.

### Workflow / approvals — **Temporal (open source), but Phase 3.** Durable execution is the right
tool for human-in-the-loop approval workflows and long-running tool orchestration. You do not need
it yet. Adopt when approval workflows become real.

### Observability — **OPEN SOURCE, all of it.** OpenTelemetry + Prometheus + Grafana for
metrics/traces; Langfuse (open source) for LLM-specific traces if devs want them. **Do not
conflate dev-facing traces with the evidence log** — they are different artifacts for different
audiences (engineers vs. auditors). Build the evidence log; buy the telemetry.

### Queue / streaming — **Redis now (rate limits, cache, light queue). Kafka only at real
volume.** Adding Kafka before you have the throughput is textbook premature scaling.

### Agent framework / LangGraph — **DO NOT build; use only at the execution edge.** Per the prior
design discussion: the deterministic governance core stays explicit application code. LangGraph
is complementary *only* for a dynamic multi-tool planner that sits **behind** Emet's governed
tool boundary — and even then it's how a *planner* might be built, never the governance path.
Use `langgraph` standalone (not the full LangChain tree) if adopted.

### The Execution "bus" — **correct the WebMCP framing.** The spec says execution happens
"through WebMCP." This is not right and it matters. **Server-side MCP** is the real tool-execution
standard with an ecosystem (GitHub, Slack, Jira, Salesforce all have or will have MCP servers).
**WebMCP** is a browser-agent-facing spec (client-side, Chrome-origin-trial, not on the W3C
standards track) — it is *one adapter for browser-based actions*, not the universal execution bus.
Model calls go via model APIs (LiteLLM). Tool/action calls go via **MCP**. WebMCP is a
browser-specific special case. Building the "Execution Layer" on WebMCP as the primary transport
would be building on sand.

---

## 4. Trust Engine and Risk Engine — the honest version

Separating Trust from Risk is **correct** and more sophisticated than most vendors. Trust = "how
much do we believe this answer" (about the output). Risk = "how dangerous is this request/action"
(about the operation). They must not be one number.

**But the hard truth from our own work applies to both:** a 0–100 score with hand-picked weights,
fitted to no outcome data, has **no probabilistic meaning** and will be dismantled in a model-risk
review at a bank. `RESEARCH-SUMMARY.md` and the verifier eval both say this. So:

- **Ship bands, not the scalar, until calibrated.** Verified / Partial / Unsupported for trust;
  Low / Elevated / High / Blocked for risk. The per-claim evidence table is the artifact; the
  number is decoration until it earns its place.
- **Calibrate against outcomes.** A trust score of 80 must mean "~80% of these were actually
  correct," proven on a labelled set with reliability diagrams. Until then it is a UX affordance,
  and you must say so.
- **The feedback loop is the real asset.** Human reviewers accept/override answers → that is
  ground truth → it calibrates the score and fine-tunes the verifier. Design this loop early; it
  is what compounds and what a competitor can't copy.
- **Measured verifier reality:** 87% precision, 17% false-alarm on the hard set (n=16, too small).
  The marketing claim is **"flags for human review," never "guarantees truth."** Overclaiming here
  is the exact sin the product exists to prevent.

---

## 5. Evidence integrity — the existential threat nobody listed

The threat model in the spec omits the one attack that is *fatal specifically to Emet*: **if the
evidence log can be altered, the entire product is worthless.** Emet sells the receipt. A receipt
you can forge is not a receipt.

This is a hard requirement, not a Phase 3 nicety:
- **Append-only** (already the design) — no updates, ever. Human judgement is a new `Review` row,
  not an edit.
- **Tamper-evident** — hash-chain each evidence record to its predecessor (a Merkle/blockchain-lite
  chain in Postgres), so any alteration breaks the chain and is detectable. Optionally anchor
  periodic digests to WORM storage (S3 Object Lock).
- **Cryptographically signed exports** — the certificate a customer hands an auditor must be
  verifiable and non-repudiable.
- **Separation of duties** — the people who can run Emet must not be able to silently rewrite its
  audit trail.

This is *buildable and cheap* and it is pure moat. Prioritize it above almost everything in the
dashboard spec.

---

## 6. Threat model (focused — the Emet-specific ones)

Full OWASP-LLM/STRIDE is table stakes; here are the threats that are *specific* and *severe* for
this product:

| Threat (OWASP-LLM / STRIDE) | Why it's severe for Emet | Mitigation |
|---|---|---|
| **Indirect prompt injection** via RAG/tool outputs (LLM01) | A poisoned document or tool response hijacks the agent *inside* the trusted boundary — after governance passed | Treat all retrieved/tool content as untrusted; spotlight/delimit it; the verifier checks the *answer* against sources, catching some of it; never let tool output rewrite policy |
| **Evidence tampering** (STRIDE: Tampering, Repudiation) | Fatal — see §5 | Append-only + hash-chain + signed exports |
| **Confused deputy** in tool execution (LLM08) | Agent uses Emet's elevated tool permissions to act beyond the user's rights | `authorize_action` binds every tool call to the *user's* permissions, not the agent's |
| **Cross-tenant data bleed** (STRIDE: Information Disclosure) | One leak ends the company in regulated markets | Permission-aware retrieval + cache; prefer single-tenant deploys for MVP (§7) |
| **Policy bypass via the model** (LLM06) | If the LLM can decide whether to be governed, it isn't governance | "Optional tool ≠ mandatory control" — governance is structural, never a node the agent can skip |
| **Governor evasion** | Adversarial prompts derail the classifier (we measured this — the 8B followed the injection) | Deterministic floor *before* the model; fail-closed to redact/block, never to allow |
| **Model/supply-chain** (LLM05) | A swapped or drifted model silently changes behavior | `model_attested` capture (already built) — logs what actually ran, catches version drift |

---

## 7. Multi-tenancy and scale — the contrarian call

**Do not build pooled multi-tenant SaaS first.** For regulated buyers (banks, healthcare, gov),
**single-tenant, isolated, VPC or on-prem deployment is not a limitation — it is a feature they
demand.** Data residency, isolation, and "your data never mixes with anyone's" are *selling
points*, and single-tenant is *architecturally far simpler* (no tenant-isolation bugs, which are
the highest-severity class you can ship). One deployment per customer, automated. Revisit pooled
multi-tenancy only when you have a self-serve mid-market motion — which is Phase 4, if ever.

**Scale:** design *stateless services + Postgres + a queue-shaped seam* so you *can* scale, but
build for thousands/day, not millions. Millions/day is a problem you will be thrilled to have and
can solve with money and horizontal scaling when it arrives. Building it now is the premature
optimization the whole document is at risk of.

---

## 8. What NOT to build (the most valuable section)

1. **Identity provider** — WorkOS/Keycloak.
2. **Policy evaluation engine** — Cedar/OPA. (Build the policies, not the evaluator.)
3. **LLM gateway / provider SDKs** — LiteLLM. (Keep only the attestation wrapper.)
4. **Vector database** — pgvector is not a vector DB you build; it's one you use.
5. **Agent framework** — LangGraph at the edge only, never the core.
6. **PII engine** — Presidio.
7. **Prompt-injection classifier** — Prompt Guard / Llama Guard.
8. **Observability stack** — OTel + Prometheus + Grafana + Langfuse.
9. **Workflow engine** — Temporal (and not yet).
10. **RAG connectors** — integrate, don't author; build only the permission-mapping.
11. **Your own foundation model / fine-tuned verifier from scratch** — start with off-the-shelf
    (GPT-OSS 120B today); fine-tune a MiniCheck-class checker *only* once you have labelled
    feedback data and a measured reason to.
12. **Multi-region / Kafka / pooled multi-tenancy** — until real volume forces it.

**Build only:** the verification engine, the evidence engine (with integrity), the decision
engine, the governance semantics, the trust/risk calibration + feedback loop, and the thin
attestation wrapper around routing. That is the whole company. Everything else is glue.

---

## 9. MVP roadmap

**Phase 1 — "Closeable pilot" (now → 1 quarter).** What's built + auth (WorkOS/Keycloak) +
persistent policy on Cedar/OPA + LiteLLM routing + calibrated **bands** + **evidence integrity
(hash-chain + signed export)** + **one** real RAG connector with permission inheritance +
single-tenant deploy. Start SOC 2 Type 2 observation *now*. Goal: one design partner in
production, one signed pilot.

**Phase 2 — "Defensible" (1–2 quarters).** MCP tool execution with `authorize_action` + tool
audit; Risk engine; Admin dashboard core (**Policy · Audit Explorer · Trust dashboard** only —
the three that sell); the human-review feedback loop feeding calibration. SOC 2 landing.

**Phase 3 — "Platform" (2–4 quarters).** SSO/SCIM at scale; more connectors; approval workflows
(Temporal); the governed agentic edge; ISO 42001.

**Phase 4 — "Scale" (later, demand-driven).** Pooled multi-tenancy, queues/Kafka, multi-region,
self-serve. Only when a metric forces it.

The Admin Dashboard spec is a Phase 2–3 document. For Phase 1, three views matter: **Policy,
Audit Explorer, Trust.** The org/team/SCIM/model-health/MCP-permission matrix is real and correct
— and it is not what closes your first pilot.

---

## 10. Component scorecard

*Complexity / Business-value / Operational-risk, each 1–10. Moat = contributes to defensibility.*

| Component | Cx | Val | OpRisk | Build/Buy | Moat? |
|---|---|---|---|---|---|
| Verification engine | 8 | 10 | 5 | **Build** | ★★★ |
| Evidence engine + integrity | 6 | 10 | 4 | **Build** | ★★★ |
| Decision engine (deterministic glue) | 5 | 9 | 3 | **Build** | ★★★ |
| Governance semantics / policy content | 6 | 9 | 4 | **Build** | ★★★ |
| Trust/Risk calibration + feedback loop | 8 | 9 | 5 | **Build** | ★★★ |
| Governor (request classification) | 5 | 8 | 5 | Build (small model + floor) | ★★ |
| Policy **evaluator** | 4 | 8 | 3 | **Buy** (Cedar/OPA) | ★ |
| Model routing | 3 | 6 | 4 | **Buy** (LiteLLM) + own attestation | ★ |
| Identity/SSO/SCIM | 6 | 7 | 6 | **Buy** | ✗ |
| RAG + connectors | 7 | 8 | 6 | Build permission-map, **buy** pipes | ★ |
| PII | 2 | 7 | 3 | **Buy** (Presidio) | ✗ |
| Injection/jailbreak detection | 4 | 7 | 4 | **Buy/OSS** + floor | ★ |
| Admin dashboard | 7 | 8 | 4 | Build (thin, phased) | ★ |
| Observability | 5 | 5 | 4 | **Buy/OSS** | ✗ |
| Multi-tenancy (pooled) | 9 | 4 (now) | 9 | **Defer** | ✗ |
| Scale infra (Kafka/multi-region) | 8 | 3 (now) | 7 | **Defer** | ✗ |

---

## 11. The three top-tens

### Top 10 architectural risks
1. **Scope.** Building the platform before validating the moat. The company-killer.
2. **Uncalibrated trust/risk scores** dismantled in a bank model-risk review.
3. **Evidence tampering** — no integrity layer = the product is forgeable.
4. **Indirect prompt injection** through RAG/tool content, inside the trusted boundary.
5. **Cross-tenant leakage** — one incident is fatal in regulated markets.
6. **Governor evasion** — the classifier failing on the adversarial input that matters most.
7. **Verifier over-claim** — marketing "guarantees truth" at 87% precision; one bad flag burns trust.
8. **Confused-deputy** tool execution once actions (not just answers) are in scope.
9. **Building identity/policy/gateway/connectors from scratch** — drowning in commodity maintenance.
10. **Emet itself is an unvalidated model** in the customer's risk inventory without an eval harness.

### Top 10 simplifications
1. Defer multi-tenancy → single-tenant deploys (simpler *and* more sellable).
2. Defer Kafka/multi-region/DR until volume forces them.
3. Replace custom `providers/` with LiteLLM; keep only the attestation wrapper.
4. Buy the policy evaluator (Cedar); don't hand-roll policy logic.
5. Buy identity (WorkOS/Keycloak) — zero custom auth.
6. Bands, not a marketed 0–100 score, until calibrated.
7. Ship 3 dashboard views (Policy, Audit, Trust), not fifteen.
8. One RAG connector done well (permission-aware), not twelve done shallowly.
9. Governor: deterministic floor + one small model, not a bespoke classifier.
10. Emit evidence incrementally from the existing pipeline; don't build a separate "audit service" yet.

### Top 10 investments (in priority order)
1. **Evidence integrity** — hash-chain + signed exports. Cheap, pure moat, existential.
2. **The verifier eval harness at scale** — 100+ hard cases, confidence intervals. The moat needs a number.
3. **Trust/risk calibration + the human-review feedback loop** — the compounding asset.
4. **`authorize_action`** as a first-class primitive, distinct from `verify_claim` — unlocks the agentic future safely.
5. **The governed MCP tool-call gateway** — extend the `/v1` gateway pattern to tools; be the boundary every action passes through.
6. **Cedar-based policy layer** with org/dept/user scoping and *explainable* decisions.
7. **Permission-aware RAG** on one real connector.
8. **SOC 2 Type 2 — started now** (6–12 month clock; it gates every enterprise deal).
9. **One design partner in production** — validates the assumption everything else rests on.
10. **The Audit Explorer** ("replay any request") — the demo that makes a CCO lean forward.

---

## 12. The one-paragraph verdict

The architecture's *thinking* is principal-grade: the four-layer split, deterministic-first,
evidence-everywhere, trust-vs-risk separation are all correct and better than most vendors ship.
The architecture's *scope* is the risk — it is a platform blueprint for a company that has not yet
proven its wedge. Build the narrow moat (verification, tamper-evident evidence, calibrated
trust/risk, the decision engine, the governed tool boundary) with fanatical focus; **buy or defer
everything else without sentiment**; and let a paying design partner — not this document — decide
what gets built in Phase 2. The strongest version of Emet is not the one that builds all four
layers. It is the one that builds the 15% no one else can, and is disciplined enough to rent the
other 85%.
