# Emet — Product Strategy & MVP (Source of Truth)

**Status: DECIDED. 2026-07-14.** This file supersedes the strategy content of `RESEARCH.md`, `RESEARCH-PRODUCT.md`, and `RESEARCH-MARKET.md`, which remain as evidence appendices. Where they disagree with this file, this file wins.

---

## 1. The decision

**Vision.** Emet is the **trust layer between an organization and any AI assistant.** It does not replace ChatGPT, Claude, Copilot, or Gemini. It sits between the employee and whichever model the organization allows.

**Deployment.** **Internal enterprise AI.** Not a customer-facing chatbot.

**Three pillars.** Verification · Trust Score · Compliance & Evidence.

**The problem, in one sentence:**
> An organization has employees using AI every day, cannot prove what those AIs told them, cannot prove no sensitive data left the building, and cannot tell whether any of it was true.

**The core insight — arrived at independently from three research directions, and the thing the company is actually built on:**
> **Detection is becoming a commodity. Evidence that detection ran is not.**
>
> Every lawyer sanctioned for filing AI-fabricated citations *already owned a tool that could have caught it* — the failure was process, not tooling. Air Canada's chatbot invented a refund policy that its own website contradicted; the right answer was already on the site. In both cases the gap was never the ability to catch the error. **It was the ability to prove the check happened.**

Emet's moat is therefore **the receipt, backed by a verifier good enough to make the receipt mean something.** Not the score. Not the catch. The provable check.

---

## 2. Why this, and what we rejected

| Rejected | Why |
|---|---|
| **Legal / citation checking** | Strongest researched pain (496+ sanctioned attorneys, $110K sanctions, 300+ judges requiring a signed AI certificate) — but it makes Emet a legal AI company, which is off-vision. Also: Westlaw ships a Litigation Document Analyzer and CoCounsel checks citations inline, so it was never greenfield. **Founder decision: not a legal AI company.** |
| **Customer-facing AI / chatbot guardrails** | *Moffatt v. Air Canada* makes the liability crisp and the harm provable — but this is the **application** layer, and Emet is an **internal deployment**. Off-scope by decision. |
| **Browser extension as the first chokepoint** | Chrome Enterprise already ships native admin policy over agent web actions (`GeminiActOnWebSettings`) at $6/user/mo. Palo Alto Prisma Browser, Island ($4.85B), and Microsoft Agent 365 all landed in 2026. Losing fight, wrong year. **Deferred to V2 as a surface, not a moat.** |
| **WebMCP as a bet** | W3C **Community Group Report that explicitly says it is not on the standards track.** Chrome-only, Gemini-first, origin trial expiring at Chrome 156. Tool Surface Poisoning research shows 94–100% attack success on tool hijacking. **Watch, don't build.** |
| **E-commerce / retail** | Nobody signs, nobody is liable, no forcing function. Dropped. |
| **Endpoint DLP agent** | Makes us an endpoint security vendor competing with Netskope and Zscaler on their turf, with a bank's endpoint team as the gate. Not a seed-stage motion. |

**What we are NOT pretending:** the research is unambiguous that **no regulatory framework requires answer-level factual verification.** FINRA, ISO 42001, SR 11-7, NIST AI 600-1, DORA and SOC 2 all demand *process*: stored prompt/output logs, model-version tracking, monitoring, human review. That is why the **evidence layer is the hook and verification is the differentiator** — not the other way around. Selling verification as the primary obligation is a claim a CCO will falsify in one meeting.

---

## 3. ICP

**Defined by characteristics, not industry.** The qualifying test is: *does someone at this company have to answer the question "what has our AI been telling our people, and was any of it wrong?" — and can they not answer it today?*

**Firmographics**
- **200–2,000 employees.** Big enough to have a compliance or audit function; small enough that we reach the decision-maker in two hops.
- **Employees already using AI daily** — Copilot, ChatGPT, Claude — with a policy that is either ignored or unenforced.
- **A knowledge corpus that matters**: policies, SOPs, product documentation, contracts, pricing, procedures.
- Handles sensitive data (customer records, financials, health, contracts) — so leakage is a real risk, not a theoretical one.
- Has an audit, compliance, or risk function that will eventually be asked about AI.

**The users — and this is the sharp end.** Not "employees." **Employees who speak for the company**: support agents, sales engineers, account managers, compliance associates, HR. They ask the internal AI a question and then *repeat the answer externally*. A wrong internal answer becomes an external commitment. That is where verification earns its keep in an internal deployment.

**The buyer.** Head of AI Governance / CISO / Chief Compliance Officer — whoever is *accountable* for AI use and currently has no evidence.

**The champion.** The person who has been asked "what is our AI doing?" and had to say "I don't know."

---

## 4. Core value proposition

> **Every AI answer your people rely on — governed before it's sent, verified against your own sources, and logged as evidence you can hand to an auditor.**

Today a company must buy four products that don't share a record — Purview or Netskope to control access, Bedrock Guardrails or Cleanlab to check grounding, Vanta or LogicGate for the paperwork, Datadog to observe. **None of them can answer one question end to end: "was the answer our people acted on actually right, and can you prove it?"**

Everyone owns a box. Nobody owns the line. **The line is the product.**

---

## 5. The MVP

### The user journey

1. An employee asks a question — through the Emet web console, or through any internal app whose LLM calls are routed via Emet.
2. **Gateway.** Emet enforces the model allow-list and strips sensitive data before anything leaves.
3. **Retrieval.** Emet pulls the relevant passages from the company's approved corpus.
4. **Generation.** The **organization's chosen model** answers, grounded in those sources, with inline citations. Emet does not author.
5. **Verification.** Emet decomposes the answer into atomic claims and checks each against the retrieved sources: **Supported / Partial / Unsupported**.
6. **Gate.** Any unsupported claim is flagged and capped — never averaged away.
7. **Evidence.** Everything is written to a durable, exportable record.
8. **Console.** The buyer opens a dashboard and can answer, in three clicks: *"show me every AI interaction that touched customer data last quarter — which models, what was redacted, what was blocked, what was flagged unsupported, and who reviewed it."*

### V1 features

**Pillar 1 — Verification**
- Deterministic claim splitting (in code, not by the model — this already fixed a real score-instability bug).
- Claim-level entailment against retrieved sources; per-claim verdicts with the supporting passage.
- The hard gate: an explicitly unsupported claim flags the answer and caps the score. Never averaged away.
- **An eval harness with published numbers.** Precision/recall of the *unsupported* flag against a labelled set. **Without this the verifier is an unvalidated model we are asking a customer to onboard — i.e. a liability, not an asset.**

**Pillar 2 — Trust Score**
- Lead with **bands**: Verified / Partial / Unsupported / No source, plus the per-claim table.
- The 0–100 number ships as a secondary detail view and is **calibrated against the eval harness before it is marketed as a number.** An accountable person cannot act on "87% confident"; they can act on "12 of 14 claims verified, 1 unsupported."
- **Confabulation rate over time**, per model, per use case, against a configurable threshold. This is the NIST AI 600-1 MEASURE artifact and **the one metric no competitor in the governance lane can produce.**

**Pillar 3 — Compliance & Evidence**
- Durable, immutable, exportable audit log: who asked, when, **which model and version actually ran**, what sources were retrieved, what was redacted, what was blocked and why, the per-claim verdicts, and who reviewed.
- **Enforcement events are logged.** *A block that isn't logged is a feature; a block that is logged is a control.*
- The **examiner view**: filter by date / user / model / verdict / policy, and export to CSV and PDF.
- Human review + override capture with sign-off. *(ISO 42001 A.8.4: override records are the first evidence an auditor asks for.)*
- Model allow-list and PII redaction at the gateway.
- SSO/OIDC. **No unauthenticated deployments — a security product on an open URL is a self-refuting artifact.**

### Deliberately excluded from V1

Generation as a product (we never author) · browser extension · MCP / WebMCP · endpoint agent · customer-facing chatbot guardrails · legal/citation checking · "good law" checking · spend metering · the marketed 0–100 score before calibration.

### Success metrics

| Metric | Why it decides something |
|---|---|
| **Precision of the "unsupported" flag** | A false accusation of hallucination destroys trust instantly and permanently. **The single most important number in the company.** |
| Recall on planted fabrications | Does the gate actually catch lies? |
| **Hit rate** — % of real sessions with ≥1 unsupported claim | **If this is ~0 in a real deployment, there is no product.** |
| Time-to-evidence | Can the buyer answer the examiner question in three clicks? |
| Weekly active askers / seat | Is it used, or installed and forgotten? |
| Design partner → paid conversion | The only metric that matters. |

---

## 6. Competitive positioning

| Who | What they do | What they cannot do |
|---|---|---|
| **Microsoft Purview** (prompt DLP GA'd in M365 licensing, Mar 2026), **Zscaler**, **Netskope** (AI Guardrails, Apr 2026) | Control access, inspect prompts and responses, redact | **Never check whether the answer was true.** No groundedness, no confabulation rate. |
| **WitnessAI** ($58M, Jan 2026) | Observe / Control / Protect; single audit log across employees and agents | Same — governance and logging, **no verification.** *This is our Governance Console, funded and shipped, minus the verifier.* |
| **AWS Bedrock Guardrails** ($0.10/1K text units, filters >75% of hallucinations) | Per-answer contextual grounding | **Only if you are on Bedrock.** Not model-agnostic. No governance, no compliance evidence. |
| **Cleanlab TLM, Vectara, Galileo, Patronus** | Hallucination detection and scoring | Sold to **ML engineers as observability**, not to compliance as evidence. No policy gateway, no audit artifact. |
| **Vanta, Drata, LogicGate, AuditBoard** | Manage compliance paperwork | **Never touch a live AI call.** |

**Our sentence:**
> *"Every other governance tool can tell your examiner that a prompt happened. Emet can tell them whether the answer was supported by your own approved sources — and give you a defensible hallucination rate for your risk file."*

**Be honest internally:** this is a **bundling and distribution moat, not a technology moat.** That is a legitimate strategy — Rippling, HubSpot and Datadog all won markets full of incumbents by owning the line instead of a box — but it means **execution and go-to-market decide this, not cleverness.**

---

## 7. Go-to-market

- **Land** with the evidence layer. It maps to obligations that already exist (FINRA's verbatim expectations: *"storing prompt and output logs," "tracking which model version was used and when"*; NAIC's *"records sufficient to reconstruct any specific consumer-facing decision"*; ISO 42001 A.8.4 override records). This is what gets the meeting.
- **Win** on verification. It is what makes our record worth more than WitnessAI's, and the confabulation rate is the artifact none of them can manufacture.
- **Expand** into policy enforcement, spend governance, and agent governance as the estate grows.
- **Pricing: price like a GRC module** — a platform fee ($40K–$120K/yr) plus seat tiers. **Kill "12% of base model spend."** It is unmeterable today, it has no precedent in the category, and it shrinks as token prices fall (70B inference is already $0.23–0.90 per million tokens). No compliance vendor prices on a metric the customer is actively trying to reduce.
- **Sales cycle reality:** SOC 2 Type 2 needs a 6–12 month observation window and is the literal first question on a 200-item security questionnaire. **Start it now.** Then scope ISO 42001, which is becoming a procurement gate for AI vendors.
- **Year 1, honestly:** 2–4 design partners, one converting. **Not 3 paid enterprise logos.** Investors trust the honest number; a CCO who hears "3 bank logos in year one" from a pre-SOC-2 seed company knows instantly you have never been through enterprise procurement.

---

## 8. Customer validation plan — the binding constraint

**Four research files. Zero customer conversations.** Every load-bearing assumption below is *unverified*, and no further research can resolve any of them. This is now the critical path — ahead of code.

**The assumptions, in order of how badly we need them true:**

1. **Will anyone pay for a measured confabulation rate?** Research explicitly *"found no buyer saying it out loud."* This is the foundation of the differentiation and it is untested.
2. **Is the hit rate non-zero?** If a real deployment surfaces almost no unsupported claims, the verifier has nothing to catch and the product is a logging tool.
3. **Does the buyer say "Purview already covers this"?** If yes, the governance hook fails and we lead with something else.
4. **Who signs — CISO, CCO, or IT?** Determines the entire sales motion.

**The plan:** 10 conversations in 3 weeks with Heads of AI Governance / CISOs / CCOs at 200–2,000-person firms already using AI. Ask what they *did* last quarter, not what they *would* find useful.

**The one question that decides everything:**
> *"If I could show you every AI interaction in your company — what was asked, which model answered, what data was redacted, which answers weren't supported by your own documents, and who reviewed them — would that go in your risk file, and would you pay for it?"*

If the answer is *"we already have that"* or *"nobody's asking me for that,"* the strategy is wrong and we should know in three weeks, not three quarters.

---

## 9. Open risks

- **The differentiator is not the hook.** Verification is what we're proud of; the audit trail is what gets bought. If we lead with verification, we lose the meeting.
- **Verification accuracy has a ceiling.** State-of-the-art claim verifiers achieve ~75–85% at claim level, and the best precision measured in the citation-hallucination benchmark was **76%** — one flag in four was a false alarm. **The marketing claim must be "flags for human review," never "guarantees truth."** Overclaiming here would be the exact sin the product exists to prevent.
- **The lane is crowded and we are late to control.** We win on bundle and execution or not at all.
- **We are our own worst compliance risk.** No SOC 2, no ISO 42001, no auth. A bank's InfoSec reviewer ends the meeting on any one of these.
- **Emet becomes a model in the customer's own risk inventory.** Without the eval harness, we are asking them to onboard an unvalidated model — a liability, not an asset.

---

## 10. Technical appendix — what we recommend and why

*Rationale only. No implementation detail. The current prototype is a proof of concept and is not sacred.*

| Technology | Verdict | Why |
|---|---|---|
| **Gateway / OpenAI-compatible proxy** | **Yes — the primary surface** | The cheapest possible path into the request path. Any internal app or script changes one base URL and Emet is in the line. This *is* the trust layer, and it requires no endpoint agent, no browser fight, and no procurement. |
| **RAG (retrieval)** | **Yes — mandatory** | You cannot verify a claim without a ground truth to verify it against. Retrieval is what *makes* verification possible; it is not an optional feature. |
| **Vector database — `pgvector`, not a separate service** | **Yes** | Internal corpus retrieval is genuinely similarity-based, so embeddings are needed. But use Postgres with `pgvector`: **one database for the evidence log and the vectors.** A dedicated vector DB (Pinecone/Weaviate) adds an operational dependency for no benefit at this scale. |
| **Postgres** | **Yes** | The evidence log is the product. In-memory state is worth nothing to an auditor. |
| **Verification model** | **Yes — this is the only original IP** | A *fine-tuned* small checker, not a generic LLM with a JSON prompt. Fine-tuned verifiers (MiniCheck-class) match or beat frontier models at a fraction of the cost. **A generic 8B-as-judge is the weakest defensible configuration.** Benchmark it. Note **Bespoke-MiniCheck-7B is CC BY-NC — commercial use requires a licence.** |
| **Deterministic claim splitting** | **Yes — keep** | Letting the model choose the split made the same answer decompose into 11 claims one run and 1 the next, and the score bounced 87/93/37. Split in code; the model only assigns verdicts. **This is a hard-won lesson; do not undo it.** |
| **Microsoft Presidio (PII)** | **Yes — adopt, don't build** | Real NER-based detection plus a reversible **anonymize → process → deanonymize** pipeline. The current five regexes are not a DLP engine and a security reviewer will know in seconds. |
| **Model routing (multi-provider)** | **Yes — it is the vision** | Model-agnosticism is pillar zero. *Note: the prototype's model picker does not actually route — every answer is generated by Llama 70B regardless of selection, and the audit log records the model that never ran. For an attestation product this is the most damaging bug in the repo. Fix it in the rebuild.* |
| **Eval harness (RAGTruth, HaluBench)** | **Yes — highest-value engineering** | The gate is the company and it has never been measured. Until it is, there is nothing to sell and nothing to defend. |
| **LangChain / LlamaIndex** | **No for the core. Yes as an integration.** | The pipeline is linear, not agentic — LangChain buys abstraction we don't need at the cost of debuggability we do. **But** shipping a LangChain callback handler and a Semantic Kernel filter is cheap distribution into apps enterprises already build. Integrate with it; don't build on it. |
| **MCP** | **Not for enforcement. Later, for distribution.** | **An optional tool cannot be a mandatory control** — the model that is hallucinating is exactly the model that won't call your verifier. MCP is structurally blind to enforcement. It is, however, a good V2 distribution channel: expose Emet's verifier as a tool inside Claude Desktop / Cursor / Copilot. |
| **WebMCP** | **No. Watch only.** | A W3C Community Group Report that **explicitly states it is not on the standards track.** Chrome-only, Gemini-first, origin trial expires at Chrome 156. Chrome Enterprise already ships native agent-action policy. **Do not bet the company on one vendor's experiment.** |
| **Browser extension** | **V2, as a surface — never as the moat** | It is how you reach employees using public AI. It is not defensible: Google controls the extension API and is shipping the same controls natively. |
| **Streaming** | **Yes, V1.5** | Stream the answer; attach verdicts ~1s after the last token. This converts the deck's indefensible "+250ms p50" into a defensible **"zero added time-to-first-token."** No source anywhere supports +250ms for claim-level LLM verification. |
| **Inference provider** | **Move off the NVIDIA free tier immediately** | ~40 RPM, non-production by NVIDIA's own terms, and it 429s with two concurrent users. Groq's Developer tier (~1,000 RPM, sub-second TTFT) fixes it in hours for single-digit dollars. |

---

## 11. What happens next, in order

1. **Start the 10 customer conversations.** This is the critical path. Everything below is wasted if assumption #1 is false.
2. **Start the SOC 2 Type 2 observation window.** It gates revenue and it takes 6–12 months. Starting today is already late.
3. **Build the evidence layer** — durable log, model-version capture, examiner view, export. This is what gets bought.
4. **Measure the verifier.** Publish precision/recall of the unsupported flag. This is what makes the evidence worth something.
5. **Then** everything else.

**The one-line version, for Eric:**
> *We are not selling a smarter AI. We are selling the receipt that proves the AI was checked — and a verifier good enough that the receipt means something.*
