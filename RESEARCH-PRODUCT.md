# Emet AI — The Compliance Product Question

Researched 2026-07-14. Companion to `RESEARCH.md` (which covers the technical side). This file answers one question: **if the point of Emet is to solve compliance, is there a real, owned, budgeted problem — and is Emet's mechanic the thing that solves it?**

---

## The answer, stated plainly

**Emet is being built as "verified answers" and will have to be sold as "provable control." The deck conflates them, and the conflation is expensive: it has caused the team to build the demo-impressive half and stub the half that gets the cheque.**

The finding that decides this:

> **No regulatory framework in scope requires answer-level factual verification.** FINRA's own 2026 report — the single most relevant document for the beachhead — treats accuracy monitoring as an *effective practice*, not an obligation. What it *does* expect firms to have: a governance framework, written policies, pre-deployment testing, **stored prompt and output logs**, **tracking which model version was used and when**, ongoing monitoring, and human-in-the-loop review ([FINRA 2026 Annual Regulatory Oversight Report, GenAI section](https://www.finra.org/rules-guidance/guidance/reports/2026-finra-annual-regulatory-oversight-report/gen-ai)).

Read that list against the MVP. Every item on it is a **record-keeping and process** obligation. Emet's audit log is in-memory, there is no auth, no model-version tracking, no persistence, no export. The Truth Score — the thing the deck leads with and the code is built around — appears **nowhere** in any obligation, in any framework reviewed here.

So:

- **"Verified answers"** is a productivity/quality claim. Its buyer is the user's line-of-business manager, its budget is soft, and no regulator is asking for it.
- **"Provable control"** is a risk-posture claim. Its buyer is the second line (Compliance/MRM) with the CISO increasingly holding the purse, its budget line exists and is growing (Gartner: $492M in 2026, →$1B by 2030 — [Gartner press release, Feb 2026](https://www.gartner.com/en/newsroom/press-releases/2026-02-17-gartner-global-ai-regulations-fuel-billion-dollar-market-for-ai-governance-platforms)), and it has a hard forcing function (exams and audits).

**A regulated bank writes the cheque for provable control.** But — critical caveat — the control lane is crowded and Emet is late to it (§3.4). The only defensible position is a **synthesis**: *sell control, differentiate on verification-as-evidence*. Verification is not the product; it is the thing that makes Emet's control story better than WitnessAI's and Purview's, and it is the only mechanic that produces a **measured confabulation rate** — which NIST *does* ask for (§2.3).

---

## 1. Is the compliance pain real, and who owns it?

### 1.1 Shadow AI: the behavioral problem is real; the *budgeted* problem is "governance," not "hallucination"

The behavior data is unambiguous:
- **66% of workers who used AI did so believing it was against company policy** (72% at 1,500+ employees) ([PagerDuty shadow-AI survey 2026](https://www.pagerduty.com/blog/ai/shadow-ai-workplace-survey-2026/)).
- **27% of enterprise employees have entered confidential company data into public AI tools**; 34% have entered customer data ([Okta/Cybersecurity Dive](https://www.cybersecuritydive.com/news/shadow-ai-enterprise-data-policies-okta/821344/); [Airia shadow-AI stats 2026](https://airia.com/shadow-ai-statistics-key-data-points-every-ciso-needs-in-2026/)).
- **39% would rather use AI without telling anyone** ([PagerDuty](https://www.pagerduty.com/blog/ai/shadow-ai-workplace-survey-2026/)).
- Shadow AI is claimed to cost ~$412K/year in direct losses per org ([CloudEagle AI governance trends 2026](https://www.cloudeagle.ai/blogs/ai-governance-trends)) — treat this number with suspicion, it's vendor-sourced.

And the budget is real: **72% of organizations expect GRC technology budgets to increase, with AI governance the #1 investment priority (43%)** ([CloudEagle](https://www.cloudeagle.ai/blogs/ai-governance-trends)). Gartner puts dedicated AI-governance-platform spend at $492M in 2026 growing ~45% CAGR, and explicitly names **financial services as among the first serious buyers** ([Gartner](https://www.gartner.com/en/newsroom/press-releases/2026-02-17-gartner-global-ai-regulations-fuel-billion-dollar-market-for-ai-governance-platforms)).

**But note what that money buys.** It is being spent on *discovery, policy enforcement, logging, inventory, and attestation* — the DLP/governance stack. None of the survey or market data shows anyone budgeting for "answer accuracy."

### 1.2 Enforcement: there is a forcing function, but it is NOT fines for hallucination

Be careful here — the deck's instinct will be to reach for enforcement, and the honest picture is narrower:

- **Enforcement that exists** is *AI-washing*: SEC v. Delphia and SEC v. Rimar Capital (March 2025) — firms that **misrepresented their AI capabilities to investors** ([NYSBA on AI-washing enforcement](https://nysba.org/regulating-ai-deception-in-financial-markets-how-the-sec-can-combat-ai-washing-through-aggressive-enforcement/); [Lexology 2026 securities enforcement predictions](https://www.lexology.com/library/detail.aspx?g=208272dc-fca1-4c22-93a3-254bb7413a26)). **Emet does not prevent this. Do not cite it as your forcing function** — a CCO will immediately see it's unrelated.
- **I found no enforcement action, anywhere, against a financial firm for a hallucinated internal AI answer.** If you claim one in the deck, you will be asked for it. There is one 2024 FINRA action touching a flawed ML program used for AML compliance ([Lexology](https://www.lexology.com/library/detail.aspx?g=208272dc-fca1-4c22-93a3-254bb7413a26)) — that is about a *deficient control*, which reinforces the "provable control" framing, not the accuracy framing.

**The actual forcing function is the exam and the audit, not the fine.** Concretely:
- FINRA's 2026 report carries a **standalone GenAI section for the first time** — the well-understood signal in this industry that examiners will ask about it this cycle ([Baker Donelson, FINRA's GenAI Playbook](https://www.bakerdonelson.com/finras-genai-playbook-real-accountability-for-broker-dealers); [Kroll, broker-dealer priorities Q1 2026](https://www.kroll.com/en/publications/financial-compliance-regulation/broker-dealer-regulatory-priorities-q1-2026)).
- "Examiners typically want to understand three things: **what the system does, who oversees it, and how risks are identified.** Firms that cannot clearly explain their AI workflows tend to face longer, more detailed follow-up requests" ([SurgeONE on 2026 SEC/FINRA exam priorities](https://www.surgeone.ai/blog/2026-planning-for-sec-and-finra-examination-priorities-in-a-principle-based-ai-heavy-environment)).
- **DORA** (in force since Jan 17, 2025) requires EU financial entities to maintain a **register of information** on every ICT third-party arrangement — and AI vendors count. The register must record the function supported, criticality, data categories, and data location, and is **submitted annually to the national competent authority** ([DeepInspect on DORA third-party AI risk](https://www.deepinspect.ai/blog/dora-third-party-ai-risk); [Legiscope, DORA Art. 28(3)](https://www.legiscope.com/blog/dora-third-party-risk-management.html)).

That is the buy trigger: *"We have an exam in Q3 / internal audit opened a finding / we owe the regulator a register entry, and right now I cannot produce a record of what our people asked an LLM and what it told them."* That is a **deadline**, and it is the sentence the pitch should open with.

### 1.3 Who actually signs?

The deck says CISO (economic), CCO (co-sponsor), CIO (rollout). **Half right, and the half that's wrong matters.**

- The market has genuinely shifted toward the CISO: *"Three years ago, AI governance was a Legal and Compliance conversation. Today it lands on the CISO's desk"* ([IANS Research, The CISO's Expanding AI Mandate, Feb 2026](https://www.iansresearch.com/resources/all-blogs/post/security-blog/2026/02/06/the-cisos-expanding-ai-mandate--leading-governance-in-2026)). AI-governance spend is showing up as the top line-item **inside GRC budgets** ([CloudEagle](https://www.cloudeagle.ai/blogs/ai-governance-trends)).
- But in a bank, the *requirement* is set by the **second line**: the AI/model governance committee, staffed by Compliance, Risk, and Model Risk Management, is what approves use cases and defines what evidence must exist ([KPMG on AI governance for financial companies](https://kpmg.com/de/en/industries/financial-services/ai-governance-and-compliance-fuer-finanzunternehmen.html); [Bank Director on AI risk management](https://www.bankdirector.com/article/common-use-cases-and-risk-management-for-ai-in-banking/)). SR 11-7-lineage model risk management demands "development documentation, independent validation, and ongoing monitoring," and explicitly expects **vendors to supply documentation sufficient to support the firm's own MRM program** ([InnReg, AI in financial services](https://www.innreg.com/blog/ai-in-financial-services)).
- Practical reading: **CISO or Head of AI Governance signs; the CCO/MRM function writes the requirements that decide whether you're even eligible.** Only 26% of companies say their governance frameworks are fully aligned with their AI adoption ([Corporate Compliance Insights, July 2026](https://www.corporatecomplianceinsights.com/news-roundup-july-8-2026/)) — the gap is real, and it is a *governance* gap.

**Implication:** you have two audiences and they want different demos. The CISO wants to see control and blast-radius reduction. The CCO wants to see the artifact she can hand an examiner. Build for the CCO's artifact — it's the harder, more differentiated thing, and it makes the CISO's case for him.

---

## 2. What a compliance officer / auditor actually requires

### 2.1 The evidence an examiner or auditor asks for

Across FINRA, ISO 42001, and internal-audit practice, the requested artifacts converge on a short, boring, *very buildable* list:

| Artifact | Source |
|---|---|
| Written AI policy + approved/prohibited use categories, and an exception process | [FINRA 2026](https://www.finra.org/rules-guidance/guidance/reports/2026-finra-annual-regulatory-oversight-report/gen-ai); [ComplianceHub on FINRA GenAI governance](https://compliancehub.wiki/finra-2026-genai-governance-financial-services/) |
| **AI system / use-case inventory** with functionality, risks, controls | [ISO 42001 documentation set](https://www.isms.online/iso-42001/annex-a-controls/); internal-audit practice |
| **Prompt and output logs**, sufficient for supervisory review | FINRA 2026 (verbatim: *"storing prompt and output logs for accountability and troubleshooting"*) |
| **Model version tracking** — which model, when | FINRA 2026 (verbatim: *"tracking which model version was used and when"*) |
| Pre-deployment testing results (accuracy, reliability, bias) + **ongoing** post-deployment monitoring | FINRA 2026 (*"pre-deployment testing is necessary but not sufficient"*) |
| **Human oversight records**: who reviewed, what was overridden, escalation paths | [ISO 42001 A.8.4 — *"documented procedures for reviewing AI-generated decisions, escalation paths, and override records are the evidence an auditor will request first"*](https://mindsetcyber.com.au/iso-42001-controls-list/) |
| An audit trail showing **who asked, what sources were used, what was generated, who reviewed it, what changed** | [internal-audit AI control practice](https://www.strikegraph.com/blog/ai-internal-compliance-audit) |
| Third-party/vendor register entry (function, criticality, data category, location) | [DORA Art. 28(3)](https://www.legiscope.com/blog/dora-third-party-risk-management.html) |
| Measured **confabulation rate** + defined error threshold + disclosure protocol | [NIST AI 600-1](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf); [Modulos mapping](https://docs.modulos.ai/frameworks/nist-ai-rmf/generative-ai-profile) |

Note the shape of that list. It is **records, inventory, and process**. It is not "was this answer true."

### 2.2 Emet's honest control-coverage map

Brutal version — this is the exercise a CCO will run, so run it first:

| Emet output | Control it maps to | Honest verdict |
|---|---|---|
| **Audit log (prompt, response, sources, user, timestamp)** | FINRA 3110/4511 prompt-and-output logging; ISO 42001 traceability; internal-audit trail | **SATISFIES — and it's the highest-value thing Emet has.** Except it's in-memory today, so today it satisfies *nothing*. |
| **Model allow-list / blocked-model refusal** | FINRA 3110 (approved-use policy enforcement); ISO 42001 A.6 lifecycle/approval; NIST GOVERN | **SATISFIES**, if enforcement is logged and exportable. Also the *only* item that produces preventive evidence, not just detective. |
| **PII redaction before egress** | GLBA/data-protection, DLP control, DORA data-category mapping, ISO 27001/42001 data controls | **SATISFIES** — but this is the most commoditized thing in the stack (Purview, Zscaler, Netskope, WitnessAI all do it). Table stakes, not a wedge. |
| **Model-version tracking** | FINRA 3110 (verbatim expectation) | **DOES NOT EXIST.** One line of code. Ship it. |
| **Per-claim verdicts (SUPPORTED/PARTIAL/UNSUPPORTED) with source links** | ISO 42001 A.8.4 human oversight (*"monitoring of AI output accuracy and consistency"*); NIST MEASURE (confabulation testing); FINRA's *"regular checks for errors"* effective practice | **PARTIALLY SATISFIES — and this is the differentiated part.** It is evidence *for* a required control (ongoing monitoring / human review), not a required control itself. |
| **Truth Score (0–100)** | *nothing* | **MAPS TO NO NAMED CONTROL IN ANY FRAMEWORK REVIEWED.** It is a UX affordance and a sales device. It is not compliance. |
| **Grounded generation with citations** | Supports human review efficiency; ISO 42001 transparency | **PARTIAL / INDIRECT.** Helps a reviewer do their job faster. No framework requires citations. |
| Human review workflow, sign-off, override capture | ISO 42001 A.8.4 (the first thing an auditor asks for) | **DOES NOT EXIST.** Big gap. |
| Use-case / AI system inventory | ISO 42001, FINRA governance framework, DORA register | **DOES NOT EXIST.** Big gap. |
| Policy attestation, exception workflow, periodic access review | FINRA governance framework; SOC 2 | **DOES NOT EXIST.** |
| Measured hallucination rate over time, with threshold | NIST AI 600-1 MEASURE | **DOES NOT EXIST** — but Emet is the only vendor in its comp set *architecturally able to produce it*. See §5. |

**Score: Emet genuinely satisfies 3 of ~11 requested control artifacts, and the 3 it satisfies are the ones it has stubbed.** Meanwhile the feature it built most carefully (the score) maps to zero.

### 2.3 Does any framework require answer-level factual verification?

**No.** This was the highest-value question in the brief and the answer is clean:

- **FINRA 2026** — verified directly from the primary source. Hallucination is *named as a risk*. The response FINRA asks for is testing, monitoring, logging, and human review. The report **does not require firms to verify the factual accuracy of AI outputs**; accuracy monitoring is framed as an effective practice ([FINRA GenAI section](https://www.finra.org/rules-guidance/guidance/reports/2026-finra-annual-regulatory-oversight-report/gen-ai)).
- **ISO 42001** — 38 Annex A controls; the closest is **A.8.4 human oversight**, which requires *"monitoring of AI output accuracy and consistency"* and override records. That is a *process* obligation on the firm, and per-claim verdicts are **excellent evidence for it** — but the standard demands the oversight process, not a verification engine ([ISMS.online Annex A](https://www.isms.online/iso-42001/annex-a-controls/); [Mindset Cyber, 38 controls](https://mindsetcyber.com.au/iso-42001-controls-list/)).
- **NIST AI 600-1** — the strongest hook. Names **confabulation** as one of 12 GenAI risks and asks organizations to *"measure and monitor confabulation rates, set acceptable error thresholds, implement output validation controls"* ([NIST AI 600-1](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf); [Modulos](https://docs.modulos.ai/frameworks/nist-ai-rmf/generative-ai-profile)). Note carefully: it asks for a **rate**, aggregate, with a threshold. Not a per-answer score shown to a user. NIST is also *voluntary*.
- **SR 11-7 / model risk lineage** — demands documentation, independent validation, ongoing monitoring. LLM-specific commentary converges on continuous output monitoring *because* pre-deployment validation is insufficient for stochastic models. Again: monitoring as process.
- **EU AI Act** — transparency and risk-management obligations; internal Q&A assistants are largely not Annex III high-risk, and high-risk deadlines slipped to Dec 2027 (see `RESEARCH.md` §2.2).
- **SOC 2 / DORA** — organizational and third-party controls. Nothing about answer truth.

**This is the positioning problem, named:** *the regulations demand process; Emet sells accuracy.* The fix is not to abandon the verifier — it is to **re-cast the verifier as the machine that produces the evidence the process requires**: a defensible, measurable hallucination rate for the model-risk file, and a per-claim, source-linked record for exam evidence and for the human reviewer. Same code. Completely different sentence.

### 2.4 ISO 42001 is becoming the checkbox — and it's a gate on Emet, not a feature of Emet

ISO 42001 has moved from standard to **procurement requirement**: AI vendors are being asked for it because buyers *"need evidence that model governance, risk review, human oversight, data controls, monitoring and accountability operate under an auditable management system"* ([Bright Defense: ISO 42001 moves from AI standard to vendor requirement](https://www.brightdefense.com/news/iso-42001-moves-from-ai-standard-to-vendor-requirement/)). Anthropic (Jan 2025), Snowflake, Salesforce, ServiceNow, AWS have all certified ([CloudEagle on ISO 42001](https://www.cloudeagle.ai/blogs/iso-42001-requirements)). Certification takes **6–18 months**, and *"vendors without ISO 42001 may face longer security questionnaires, more custom audit requests, delayed enterprise sales cycles"*.

**Read that as a threat, not an opportunity.** Emet — an AI vendor selling *to* banks — will be asked for ISO 42001 and SOC 2 Type 2 itself. It has neither. This is a gating item on revenue, not a selling point.

---

## 3. What compliance teams buy today, and whether Emet fits the buying pattern

### 3.1 The budget line Emet would come out of

| Vendor | Price | Model |
|---|---|---|
| **MetricStream** | $75K–$150K/yr (small); $250K–$500K (mid); $750K–$1M (large) | Per app/module + admin seats ($200–$2,500/user/app) |
| **RSA Archer** | $75K–$300K+ | Enterprise platform |
| **LogicGate Risk Cloud** | $15K–$45K **per application** + named users ($2,000–2,500 full-access; $300–500 read-only) | Platform + per-app + named user |
| **AuditBoard** | $30K–$50K/yr entry; $100K+ multi-module | Module-based |
| **Vanta** | ~$10K (startup) → $30–50K (mid) → $80–120K+ (enterprise) | Per framework + add-ons |
| **Drata** | ~$15K → $100K+ | Per framework + company size |

Sources: [VendorBenchmark GRC pricing guide 2026](https://vendorbenchmark.com/benchmarks/grc-compliance-risk-management-pricing-guide); [LogicGate pricing](https://vendorbenchmark.com/vendors/logicgate-risk-cloud-pricing); [SmartSuite on MetricStream](https://www.smartsuite.com/blog/metricsstream-pricing); [SmartSuite on AuditBoard](https://www.smartsuite.com/blog/auditboard-pricing); [Sprinto on Drata pricing](https://sprinto.com/blog/drata-pricing/); [SecureLeap on Vanta pricing](https://www.secureleap.tech/blog/vanta-review-pricing-top-alternatives-for-compliance-automation). Add **15–40% for Year-1 implementation services**.

### 3.2 Your instinct on pricing is correct, and the evidence is unambiguous

**Not one compliance vendor in the category prices on a metric the customer is trying to reduce.** They price on: platform + module/app + named seats (GRC), or frameworks + company size (compliance automation). Contracts are **annual, enterprise, negotiated**, in the $30K–$500K band, with a procurement process attached.

"12% of base model spend, per seat" fails on four independent counts:
1. **Unmeterable today** — Emet has no token metering at all (per `RESEARCH.md`). You cannot invoice a percentage of a number you don't measure and the customer won't show you.
2. **Backwards incentive** — you are paid more when the customer's AI bill goes *up*. The customer's FinOps team is actively trying to drive it down; 70B token prices already fell to $0.23–0.90/1M in 2026. Your revenue deflates with the market you sit on.
3. **Wrong denominator** — the deck's "$60/seat/month of AI token spend" conflates a *seat license* (Copilot-style) with *token spend*. Actual token spend per knowledge worker is a small fraction of that. The 12% math doesn't survive a CFO with a calculator.
4. **No precedent** — the nearest analog (CloudZero at ~1–3% of cloud spend) draws exactly this criticism: hard to justify, misaligned, drives buyers to flat-priced rivals ([CostPatrol on CloudZero pricing](https://costpatrol.io/blog/cloudzero-pricing)).

**Recommendation: price like a GRC module.** A platform fee ($40K–$120K/yr for a bank, landing inside the AI-governance line that 43% of GRC buyers say is their top 2026 priority) plus seat tiers. Keep it boring; boring is what procurement approves.

### 3.3 What kills the deal — and is "3 logos in Year 1" credible?

**No. Not for signed, paid bank contracts.** The gates:

- *"The moment you try to sell to an enterprise customer... their InfoSec, Legal, and Procurement teams will get involved. They will send you a **200-item security questionnaire**, and at the top of that list will be one question: **Do you have a current SOC 2 Type 2 report?**"* ([Clearly AI on security & startups](https://clearly-ai.com/blog/security-soc-2-startups))
- **SOC 2 Type 2 requires an observation window of 6–12 months** ([Workstreet SOC 2 for startups](https://www.workstreet.com/blog/soc-2-for-startups)). Guidance for anyone selling into banks: **start ~6 months before your first major sales push** ([Johanson Group](https://www.johansonllp.com/blog/soc-2-for-start-ups)).
- Add: ISO 42001 pressure (§2.4), DORA register/exit-strategy/contract-addendum requirements for EU entities ([DeepInspect](https://www.deepinspect.ai/blog/dora-ai-third-party-risk)), data-residency and on-prem demands, and a TPRM cycle that realistically runs **9–18 months** from first meeting to signature for a net-new vendor with no track record.

Today Emet has: no auth, no SOC 2, no ISO 42001, in-memory state, and a **public unauthenticated Cloudflare quick-tunnel** hosting a product whose pitch is "we stop uncontrolled AI data exposure." That last one is not a gap; it is a credibility event. A bank's InfoSec reviewer will end the meeting.

**Realistic Year 1: 2–4 unpaid design partners / sandboxed pilots (likely at fintechs, RIAs, or regional banks — not tier-1), one of which converts to a paid contract if SOC 2 lands early.** Say that in the deck. Sophisticated investors will trust the honest number more than the aspirational one; a CCO who hears "3 bank logos in year one" from a pre-SOC-2 seed company knows immediately that you have never been through a bank procurement.

### 3.4 The competitive reality for the *control* product (this is the uncomfortable part)

If Emet repositions to provable control, it walks into a lane that is already funded and shipping:

- **WitnessAI** — $58M raised (Jan 2026, led by Sound Ventures). Three modules: **Observe** (discovers/catalogs 4,000+ AI apps), **Control** (intent-based policy, RBAC, real-time sensitive-data redaction/tokenization), **Protect** (runtime defense). Explicitly markets *"detailed audit trails, policy enforcement, and real-time redaction for regulatory needs"* and *"one policy framework to employees and agents... captured in a single audit log"* ([witness.ai](https://witness.ai/product/); [AppSecSanta review](https://appsecsanta.com/witnessai)). **This is Emet's Governance Console, funded, shipped, and with a sales team — minus the verifier.**
- **Microsoft Purview** — prompt-level DLP GA'd in M365 licensing (March 2026); shadow-AI discovery via DSPM for AI; the bank already owns it (see `RESEARCH.md` §2.1).
- **Zscaler / Netskope** — inline prompt and response inspection, shipped 2026.
- **Knostic, Lasso, Credo AI, Holistic AI, OneTrust** — all in the frame ([witness.ai's own comparison post](https://witness.ai/blog/best-ai-compliance-tools-for-businesses/)).

**Emet cannot win "provable control" on control alone.** It is behind on discovery breadth, enforcement surface, integrations, and trust. What none of them have is the **verification evidence layer** — per-claim, source-linked verdicts, and therefore a *measurable confabulation rate*. That is the entire defensible surface, and it maps to NIST MEASURE and ISO 42001 A.8.4.

> **The synthesis: sell the control product (that's where the budget and the deadline are), win it on verification evidence (that's the thing the funded incumbents structurally lack).** Not "trust our answers." Rather: *"Every other governance tool can tell your examiner that a prompt happened. We can tell them whether the answer was supported by an approved source — and give you a defensible hallucination rate for your model-risk file."*

---

## 4. Use cases, ranked by compliance pull

Ranked by (regulatory forcing function × existing budget × fit of the mechanic):

**1. Supervised AI use for regulated-content work — the exam-evidence use case.** *This is the wedge.* The workflow: an advisor/analyst/compliance associate asks an internal assistant a question that touches customer data, policy, or regulated content. Today, at a broker-dealer, **that interaction is either forbidden, or it is happening and nobody has a record of it.** Who suffers: the CCO, who under FINRA 3110/4511 must be able to supervise and reconstruct it and currently cannot; and the associate, who is told "don't use ChatGPT" and does anyway (66% of workers). Forcing function: the 2026 exam cycle. Budget: the AI-governance line. Mechanic fit: perfect — the log, the model allow-list, the redaction, and the per-claim verdicts are all directly the evidence.

**2. Contract / policy deviation detection.** Strongest evidence of *pain* anywhere: Stanford's peer-reviewed study found Lexis+ AI hallucinating on >17% of queries and Westlaw AI-Assisted Research on ~33% — **with RAG**, against vendor claims of near-zero ([Journal of Empirical Legal Studies, 2025](https://onlinelibrary.wiley.com/doi/full/10.1111/jels.12413)). The mechanic fits beautifully (claims cite clauses; entailment is checkable; the MVP already catches the 90-day/30-day retention conflict). **But**: the buyer is Legal, the forcing function is malpractice risk rather than an exam, and the budget is a legal-tech budget you'd be new to. Great *second* motion, great demo asset — weaker compliance pull than #1.

**3. Regulatory change management / policy Q&A for compliance staff.** Compliance teams already have budget and already do this work manually. Pull is real but it is a *productivity* sale wearing a compliance costume — which is exactly the trap this brief is about. Sell it as efficiency, price it as efficiency, don't pretend it's a control.

**4. FINRA 2210 marketing/communications review.** Interesting but **the ground is moving against it**: FINRA has *proposed ending mandatory pre-use principal review* of retail communications in favor of risk-based procedures ([Mondaq on the Rule 2210 overhaul](https://www.mondaq.com/unitedstates/financial-services/1815772/finra-proposes-risk-based-overhaul-of-rule-2210-communications-review); [AltsWire](https://altswire.com/finra-proposes-ending-mandatory-pre-use-review-of-retail-communications/)). Note the one thing FINRA *did* say that helps you: *"AI-based review tools may be used as part of a firm's supervisory system if they are vetted, tested, and monitored"* — i.e., your eval harness is the price of entry. Park this.

**5. KYC/AML procedure lookup.** Good pain, real budget, but it competes with entrenched AML vendors and the mechanic (procedure lookup) is closer to search than to verification. Fine as a corpus for the demo; weak as a standalone wedge.

**6. Internal audit, insurance underwriting, healthcare.** Later. Underwriting drags you into actual EU-AI-Act high-risk territory and lengthens the sale.

---

## 5. What this means for the product

### 5.1 What Emet should be

**An AI supervision-and-evidence layer for regulated firms.** The product is *the record*. The verifier is what makes the record worth more than a proxy log.

Three things it must produce, in priority order:
1. **The evidence pack** — every AI interaction: who asked, what model (and version), what sources, what was redacted, what was blocked, what the per-claim verdicts were, who reviewed it, what they overrode. Durable, immutable, exportable, filterable by date/user/policy. This is the product.
2. **The policy control plane** — model allow-list, data-source scoping, redaction rules, with *enforcement events logged as evidence*. (A block that isn't logged is a feature; a block that is logged is a control.)
3. **The measurement** — a running, methodologically defensible **confabulation rate** per use case, per model, with thresholds and alerts. This is what NIST asks for, what an MRM validator needs, and what nobody else in the control lane can produce.

The Truth Score becomes an internal signal that drives (1) and (3) — and a *band* in the UI (Verified / Partial / Unsupported), not a headline number. See `RESEARCH.md` §1.5 for why the 0–100 scalar will not survive a model-validation conversation.

### 5.2 Does the current MVP point at the right thing?

**Half of it does, and it's the half that was treated as plumbing.** The gateway, the allow-list, the redaction, and the audit log are the product. The score is the demo. The team has production-hardened the demo and stubbed the product. That inversion is the single most actionable finding in this file.

### 5.3 The one demo that makes a CCO lean forward

Not a high score. **An examination.**

> Play the examiner. *"Show me every interaction with an AI system that touched customer data in the last quarter. Which models were used, and were any of them ones we haven't approved? What was redacted before it left the building? Which answers did the system flag as unsupported by our own policy documents, and who reviewed those? Show me the ones a human overrode."*
>
> Emet: three clicks. Filtered log on screen. Then a PDF/CSV export, timestamped, with the model version, the retrieved sources, the per-claim verdicts, and the reviewer sign-off.
>
> Then the killer line: **"And here is your confabulation rate for this use case this quarter: 2.1%, against a 5% threshold your model risk committee set. Last quarter it was 3.4%. That's your NIST MEASURE evidence and your SR-11-7 ongoing-monitoring artifact."**

Then, and only then, show a single answer with a wrong claim caught and flagged — as *proof the number is real*, not as the headline.

The moment that lands is the moment the CCO realizes she can answer an exam question she currently cannot answer. That is the sale.

### 5.4 What in the deck is wrong for a compliance buyer

Bluntly:

1. **The Truth Score as the hero.** It maps to no control in any framework reviewed. Leading with it tells a CCO you don't know what she's accountable for. Demote it to a band; lead with the record.
2. **"Prove it to regulators" is the right phrase attached to the wrong feature.** The deck says it and then shows a score. The thing you prove to a regulator is the *log*.
3. **"Stop unmanaged shadow-AI exposure"** is a job the buyer can now do with a license they already own (Purview prompt DLP, GA March 2026, included in E1/E3). Leading with it puts you in a fight you lose. Lead with the thing Purview *cannot* do: prove groundedness and produce a defensible hallucination rate.
4. **CISO-as-sole-economic-buyer.** The CISO increasingly signs, but the second line writes the requirements. A deck that never mentions the model risk / AI governance committee reveals you haven't met one.
5. **12% of base model spend, per seat.** Unmeterable, backwards, no precedent in the category, and it shrinks as token prices fall. Price like a GRC module.
6. **3 logos in Year 1.** Not with no SOC 2 Type 2, no auth, and a 200-question security review ahead of you. Reframe as design partners.
7. **The unauthenticated public tunnel.** Fix before any external demo. A security product demoed on an open URL is a self-refuting artifact.
8. **The six-signals-vs-four-in-code gap.** For a company whose entire brand is "we don't let unsupported claims through," shipping a deck with two unimplemented signals and one silently substituted is an existential irony. Fix the code or fix the deck this week.

### 5.5 What to build next, ordered by what unlocks a compliance sale

**(a) Makes the demo land — 1–2 weeks**

| # | Build | Why |
|---|---|---|
| 1 | **Persistent, immutable, exportable audit log** (Postgres or even SQLite): user, timestamp, prompt, **model + version**, retrieved sources, redactions applied, policy blocks, per-claim verdicts. CSV/PDF export. | This *is* the product. It maps directly to FINRA's verbatim expectations. Currently in-memory = currently worth nothing. |
| 2 | **The "examiner view"** — filter the log by user/date/policy/verdict, and export. | §5.3. This is the demo. |
| 3 | **Auth + kill the public tunnel.** | Credibility gate. Non-negotiable before any bank sees it. |
| 4 | **Rate/threshold panel: confabulation rate over time per use case, vs. a configurable threshold.** | The NIST MEASURE artifact. It is the one thing WitnessAI/Purview structurally cannot produce, and it converts the verifier from a gimmick into evidence. |
| 5 | **Replace the headline score with bands + per-claim table; keep the number in a details drawer.** | The scalar invites the calibration attack and maps to no control. The per-claim table is the auditable artifact. |
| 6 | **A one-page control map** (Emet feature → FINRA 3110/2210/4511, NIST AI 600-1, ISO 42001 A.8.4, DORA register) with the honest PARTIAL/NONE column from §2.2 included. | Showing your gaps is what a second-line buyer trusts. Hiding them is what she'll find in week two. |

**(b) Makes the deal closeable — 1–6 months**

| # | Build / do | Why |
|---|---|---|
| 7 | **Human review + override workflow with sign-off capture.** | ISO 42001 A.8.4: *"override records are the evidence an auditor will request first."* Emet has none. |
| 8 | **Use-case / AI system inventory** (register each approved use case, owner, risk tier, model, data sources). | Required by ISO 42001, FINRA's governance framework, and DORA's register. Boring, cheap, mandatory. |
| 9 | **SOC 2 Type 2** — start the observation window *now*; it is the literal first question on the questionnaire. Then scope **ISO 42001**. | Hard gate on revenue. 6–12 month window means starting today is already late. |
| 10 | **Eval harness with published numbers** (RAGTruth / HaluBench-finance; see `RESEARCH.md` §1.6). | FINRA: AI review tools may be used *"if they are vetted, tested, and monitored."* Without this, Emet is itself an unvalidated model in the bank's MRM inventory — i.e., a *liability* you're asking them to onboard. This is the deepest hole in the current story. |
| 11 | **Re-price as a GRC module** ($40K–$120K platform + seat tiers) and build the token metering anyway (for the customer's cost reporting, not your invoice). | §3.2. |
| 12 | **Vendor-diligence pack**: model card, data-flow diagram, DPA, subprocessor list, DORA-compatible contract addendum, exit strategy. | You will be asked for all of it. Having it pre-built compresses the 9–18 month cycle materially. |

---

## 6. Where I'd push back on the premise, and what I couldn't verify

**Push-back the team should hear:** there is a real chance that what Emet has built is a **productivity product wearing a compliance costume** — and the tell is that the Truth Score, the thing the team is proudest of, serves the *employee* and maps to *no control*. If you keep the current positioning, the likely outcome is a demo that impresses engineers, a CISO who says "interesting, but Purview covers my shadow-AI exposure," and a CCO who asks for the audit export and finds it doesn't persist. The pivot to provable control is not a retreat — it is the only framing where the verifier becomes strategically valuable rather than merely clever, because it turns per-claim verdicts into the one piece of evidence the funded incumbents cannot manufacture.

**Genuinely uncertain / unverified:**
- **The $412K/yr "shadow AI cost"** figure is vendor-sourced and I could not trace it to a primary study. Don't put it in the deck.
- **Whether banks will pay for a *measured confabulation rate*** is my synthesis from NIST 600-1 + MRM practice, **not something I found a buyer saying out loud.** It is the load-bearing assumption of the recommended positioning and it is exactly what the first five customer conversations should test. Ask a CCO: *"If I could give you a defensible hallucination rate for each AI use case, with the underlying evidence, would that go in your model risk file — and would you pay for it?"* If the answer is no, the wedge is weaker than this document argues.
- **I found no enforcement action for a hallucinated internal answer** anywhere in financial services. Absence of evidence, but the deck must not imply otherwise.
- **Where AI-governance budget *literally* sits** (security vs. GRC vs. IT line) is contested in the sources: Gartner/CloudEagle put it in GRC; IANS puts the accountability on the CISO. The honest read is that it is being fought over right now, which is itself useful — it means a champion in either function can find money, and neither can approve alone.
- Emet's own eligibility to *be* an approved AI vendor at a bank (SOC 2, ISO 42001, DORA addendum) is, on current evidence, the **binding constraint on revenue** — ahead of anything in the product roadmap.

---

## 7. Architecture: where does the control actually sit?

Added 2026-07-14 after a design session. Everything in the product follows from one decision — **where is the chokepoint** — so this section settles it before any code is written.

### 7.1 The four candidate chokepoints

| Surface | Coverage | Deployability | The problem with it |
|---|---|---|---|
| **Browser extension** | Browser-based AI only (~the majority of shadow AI, but not all) | **High** — MDM / Chrome-Edge policy push, no endpoint team involved | Blind to desktop apps (ChatGPT/Claude desktop, Cursor), phones, second browsers. Claiming full coverage here is a lie that gets caught in the first technical review. |
| **Endpoint agent** | Everything: clipboard, every app, every browser | **Low** — you are now an endpoint DLP vendor. Mac + Windows agents, MDM rollout, perf budget, false-positive tuning | A bank's endpoint security team is the hardest gate in the building and will not push a seed-stage agent to 10,000 machines. 12–18 months, and it is a head-on fight with Netskope, Zscaler, and WitnessAI (§3.4) on their own turf. |
| **Network proxy / SWG** | All inspected traffic | **Medium** — banks already run TLS inspection; ride it rather than replace it | You become a config change inside someone else's box. Weak commercial position, and still blind inside apps that pin certs. |
| **LLM gateway** (apps call Emet instead of OpenAI) | Only AI the company *built* | **Very high** — trivial | Wrong problem. The AI the company built is precisely the AI that isn't shadow AI. |

**Recommendation: start with the browser extension, architect for the agent, and be honest about the gap in the deck.** "Phase one governs browser-based AI, where most shadow AI happens; the endpoint agent closes the rest in phase two" is a credible roadmap that survives diligence. Claiming total coverage you do not have repeats exactly the sin the Truth Score commits (§5.4).

### 7.2 Don't block the paste — tokenize it and re-hydrate

The instinct to have a local model "convert the data to context" before it leaves is right, but *stripping* the data breaks the answer — very often the data **is** the question. The correct mechanic is **tokenize → send → re-hydrate locally**:

1. User pastes `Customer John Smith, acct 4471-2093, disputed a $12,400 wire`.
2. Local classifier + tokenizer sends `Customer PERSON_1, acct ACCT_1, disputed a $12,400 wire`.
3. The frontier model reasons over the placeholders and never sees a real identifier.
4. The response is re-hydrated **on the user's machine**. The user gets a fully useful answer and never had to think about it.

This is an established pattern (WitnessAI markets real-time redaction/tokenization; Skyflow-class vendors do de/re-identification), and its strategic virtue is that **the safe path becomes the easy path** — which is what removes the need to punish anyone (§7.3).

**Its limit, which must be understood before betting on it:** tokenization protects *identifiers*, not *semantics*. If the sensitive thing is the meaning — an unannounced acquisition, unreleased earnings, legal strategy — swapping names out protects nothing. So classification is not binary; it is a routing decision:

| Class | Action |
|---|---|
| Public / internal | Any approved model. Logged. |
| Confidential (identifiers: PII, account numbers, customer records) | Tokenize → approved model → re-hydrate locally. Logged. |
| Restricted (semantics: MNPI, deal data, bulk customer data) | Private/self-hosted model only, or refuse. Logged. |

**Every one of those routing decisions is an evidence event.** That is not a side effect — per §2.2, the log of what left the building and what didn't *is* the compliance product. A block that isn't logged is a feature; a block that is logged is a control.

### 7.3 Three strikes is the wrong mechanic — graduated supervision is the right one

The proposal on the table was: warn the user, and after three violations, cut them off.

**This backfires, and the failure mode is fatal rather than merely suboptimal.** A user on strike two does not become careful — they become **invisible**. They pick up a personal phone, photograph the screen, and retype it into ChatGPT on cellular. The behavior has not been reduced; it has been *relocated outside the telemetry*, and the telemetry is the entire product. The dashboard would show violations trending down while actual exposure went up — the worst possible outcome, because it is indistinguishable from success.

**But the instinct underneath it is correct, and it maps to a real control.** FINRA Rule 3110 requires a supervisory system *with escalation*. So build the escalation as **coaching, not punishment**:

- **First occurrence:** inline nudge — *"This looks like customer data. Protect it before sending?"* One click, tokenized, done. No friction, no blame.
- **Repeated:** surfaced to the user's manager in a weekly summary. A conversation, not a sanction.
- **Persistent:** surfaced to Compliance, with the record showing the firm noticed and acted.

Same mechanic, opposite incentive. It produces **evidence of supervision** rather than an incentive to evade — and "here is our supervisory system, our escalation path, and every intervention we made" is a sentence a CCO can take to an examiner. "We locked out three analysts" is not.

**Corollary — do not ask the user "is this production data?"** Consent prompts are click-fatigued into meaninglessness within a week, and worse, the asking *transfers the liability to the user* ("the system asked and I said no"). Classify automatically, act automatically, and ask **only** on genuine ambiguity. The prompt is a fallback, not the mechanism.

### 7.4 Can MCP solve this? Partly — and the way it fails is instructive

**The direction of the arrow is the whole answer.** MCP is a way to *give a model tools and data*: the host (Claude Desktop, Cursor, an agent) decides to call a server, and the server sees only what the host chose to send it.

**Therefore an MCP server cannot see a user pasting customer data into chatgpt.com.** There is no tool call in that flow. By the time MCP is involved at all, the paste has already reached the provider. **On the core egress problem, MCP is not a partial solution — it is structurally blind.** Egress control requires something *in the path*: extension, agent, or proxy (§7.1).

**Where MCP genuinely wins: distribution.** Shipping Emet as an MCP server (`search_approved_sources`, `verify_answer`) puts the governed corpus and the verifier *inside the tools employees already use* — no new app, no side panel, no behavior change. This directly answers "users shouldn't have to switch," and it is nearly free: a thin protocol wrapper over the existing `rag.py` and `verify.py`. Days, not months.

**The trap, stated precisely: an optional tool cannot be a mandatory control.** If verification is exposed as an MCP tool, *the model decides whether to call it* — and the model that is hallucinating is exactly the model that will not think it needs to check. A gate the model may decline to walk through is not a gate; it is a suggestion, and no examiner will accept it as evidence of supervision. **MCP is excellent for delivery and structurally wrong for enforcement.** Conflating those two is the fatal move.

### 7.5 The MCP gateway lane: I was wrong, it is already crowded

The design-session hypothesis was that *governing MCP* (agent↔tool traffic) is an uncontested next-generation chokepoint. **Checked, and that is false.** Recording it because the mistake is instructive:

- **Gartner already has an "MCP Gateways" category** with named representative vendors; Lunar.dev is listed in it, is SOC 2 certified, and reports Fortune 200 deployments ([Lunar.dev](https://www.lunar.dev/post/the-best-open-source-mcp-gateways-in-2026)).
- The field is populated and shipping: **IBM ContextForge, Docker MCP Gateway, Microsoft MCP Gateway, TrueFoundry, MintMCP, MCP Manager, Lasso Security, Composio, Bifrost** ([TrueFoundry MCP security tools](https://www.truefoundry.com/blog/best-mcp-security-tools); [obot.ai gateway comparison](https://obot.ai/blog/the-13-best-mcp-gateways-for-enterprise-teams/)).
- **MintMCP** already ships SOC 2 Type II controls, HIPAA compliance, BAA availability, audit logs, and RBAC ([MintMCP](https://www.mintmcp.com/blog/mcp-gateways-soc2-compliant-organizations)).
- **The compliance-evidence pitch is already being made in this lane**, not just the access-control one: a regulated-industry MCP gateway is expected to produce "immutable, tamper-proof logs that capture the full request and response payload, not just high-level metadata" as auditor evidence ([Tyk, MCP gateways for regulated industries](https://tyk.io/learning-center/evaluating-mcp-gateways-regulated-industries/)).

So the pattern from §3.4 **repeats exactly one layer up**: the *control and logging* position is contested and funded at both the browser/endpoint layer **and** the agent/MCP layer. Emet is late to both.

### 7.6 What actually survives both chokepoints

Strip away everything contested and one thing is left standing:

> **Nobody — not Purview, Zscaler, Netskope, or WitnessAI at the browser layer; not Lunar, IBM, MintMCP, or TrueFoundry at the MCP layer — verifies whether the *answer* was supported by the firm's approved sources, or produces a measured confabulation rate from it.**

The MCP gateways log *that a tool was called and what it returned*. They do not check whether the model's assertion is entailed by what came back. The closest thing found in the literature is a research paper doing entity-traceability checks on agent output ([arXiv 2601.07342](https://arxiv.org/pdf/2601.07342)) — a paper, not a product.

That is the wedge, and it is **chokepoint-independent**, which is the strategically important property: it holds whether the traffic arrives from a browser extension or an MCP gateway. The chokepoint is a commodity you must own to be in the game; **verification-as-evidence is the only thing that makes your log worth more than theirs.**

### 7.7 The two-horizon shape

This makes one coherent story rather than two products:

- **Now — browser extension as the chokepoint, MCP as the distribution channel.** The extension is deployable this quarter and covers where shadow AI actually happens. MCP puts the same governed retrieval and verification inside Claude Desktop / Cursor / Copilot with no behavior change. **One backend serves both.**
- **Next — re-aim, don't rebuild.** As agents land in the enterprise, the same policy engine and the same evidence log point at MCP tool traffic. The classifier, the tokenizer, the audit schema, and the verifier are unchanged; only the ingress differs.

The sentence that makes it one story: *"We govern and verify every AI interaction — today that's your employees in a browser, tomorrow it's your agents calling tools, and it's one policy engine and one audit trail across both."* A CISO buying the first thing is buying insurance against the second — which is a genuine reason to choose a startup over Purview, and one of the few that survives contact with procurement.

### 7.8 Open questions this section does not settle

- **Timing risk on the MCP horizon.** Very few banks run MCP-based agents in production *today*. That is a 2027 budget with a 2027 sales cycle. It is a reason to *architect* for MCP, not a reason to fund the company on it — and a deck that leans on it will be read as vapor.
- **Is the browser-only coverage gap disqualifying?** Unknown. It depends on whether a bank's desktop-app usage is material, and whether MDM can simply block those apps (in a locked-down bank, plausibly yes — which would make the extension's coverage far better than it looks on paper). **Worth asking a design partner directly.**
- **Does the local classifier need a local model at all?** A small on-device classifier is the privacy-preserving story, but it adds a deployment burden. A server-side classifier inside the tenant's own VPC may be sufficient and far easier to ship. Unresolved.
- The load-bearing assumption from §6 is unchanged and still untested: **that a bank will pay for a measured confabulation rate.** Every recommendation in §7.6 rests on it.
