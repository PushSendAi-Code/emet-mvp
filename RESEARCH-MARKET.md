# Emet AI — Market, Vertical, and Agentic-Shift Research

Researched 2026-07-14. Third of three files. Companions: `RESEARCH.md` (technical) and `RESEARCH-PRODUCT.md` (compliance-buyer reality). **This file assumes the vertical is open and the idea can change.**

Headline, up front:

- **Part 1:** Hallucination is a real and *rising* blocker (55.4% name it the top adoption barrier) — but the largest blockers to enterprise AI are organizational and data-readiness failures that **no verification product can fix**. Emet is selling into a genuine problem that is not the biggest problem.
- **Part 2:** **Legal is the #1 vertical and it is not close** — but the wedge is not "another Harvey," it is a *citation-and-authority checker* that sits over other tools' output. 1,490+ tracked hallucination cases, $110K sanctions, bar suspensions. This is the purest expression of Emet's existing mechanic anywhere in the economy.
- **Part 3:** The founder's WebMCP chokepoint thesis is **half right and strategically dangerous.** The browser *is* becoming the right control point for agentic action. **A third-party extension is the wrong form of it** — Chrome Enterprise already ships native admin policies over agent web actions (`GeminiActOnWebSettings`), and Palo Alto/Island/Microsoft own the durable version. Do not bet the company on it in 2026.
- **Part 4:** Recommendation is direction (b) — verticalize on legal citation/authority verification — with the evidence layer from `RESEARCH-PRODUCT.md` carried forward as the product's second half.

---

## Part 1 — What actually blocks enterprise AI

### 1.1 The "95% of pilots fail" claim: real report, badly reported, don't cite it naked

The source is **MIT Project NANDA, "The GenAI Divide: State of AI in Business 2025"** ([primary PDF](https://mlq.ai/media/quarterly_decks/v0.1_State_of_AI_in_Business_2025_Report.pdf); [Fortune coverage](https://fortune.com/2025/08/18/mit-report-95-percent-generative-ai-pilots-at-companies-failing-cfo/)). Method: 150 leader interviews, 350 employee surveys, 300 public deployments. The finding is narrower than the headline: **95% of pilots failed to deliver a measurable P&L return** — not "AI doesn't work."

It has been substantively contested. Critics cite methodology opacity, insufficient detail for replication, missing sample validation, and no published review process; Futuriom called it *"an irresponsible and unfounded picture of what's happening in Enterprise AI"* ([Futuriom](https://www.futuriom.com/articles/news/why-we-dont-believe-mit-nandas-werid-ai-study/2025/08); [Sify: "misread by all"](https://www.sify.com/ai-analytics/95-companies-failing-with-ai-an-mit-nanda-report-misread-by-all/)). There is also an obvious conflict: NANDA is itself an agentic-protocol project, and the report's implied remedy is more agentic infrastructure.

**Corroborating (better) numbers:** RAND finds **80.3%** of enterprise AI projects fail to deliver promised value (33.8% abandoned pre-production; 28.4% reach production but underdeliver; 18.1% never recover investment). Gartner (April 2026): **only 28% of AI use cases fully meet ROI expectations** ([via CIO Dive](https://www.ciodive.com/news/why-enterprise-ai-pilots-fail/808751/); [Business Standard](https://www.business-standard.com/amp/technology/artificial-intelligence/experts-explain-why-enterprise-ai-projects-struggle-to-move-beyond-pilots-126063000622_1.html)). **Use the RAND/Gartner numbers, not the MIT one** — the MIT number is now a reputational liability in any room containing someone who read the critiques.

### 1.2 Why they fail — ranked, and split by whether software can fix it

| Rank | Cause | Evidence | Can a product fix it? |
|---|---|---|---|
| 1 | **Data readiness / quality** | Gartner: **85% of AI projects fail due to poor data quality**; through 2026, orgs will abandon **60% of AI projects unsupported by AI-ready data** ([CIO Dive](https://www.ciodive.com/news/why-enterprise-ai-pilots-fail/808751/)) | **No.** This is a multi-year data-engineering program. |
| 2 | **Process not redesigned** | McKinsey: **~80% of organizations layer AI on top of existing processes** without rethinking workflow ([via aiassemblylines](https://aiassemblylines.com/post/why-ai-pilots-fail-to-scale)) | **No.** Organizational. |
| 3 | **Skills / change management** | Deloitte *State of AI in the Enterprise 2026* (n=3,235 leaders): insufficient worker skills is the **single biggest barrier**; only **37%** invested meaningfully in change management/training ([Deloitte](https://www.deloitte.com/us/en/what-we-do/capabilities/applied-artificial-intelligence/content/state-of-ai-in-the-enterprise.html)) | **No.** |
| 4 | **Security / privacy / legal-regulatory** | Deloitte: data privacy & security **73%**, legal & regulatory compliance **50%**, governance capabilities **46%** | **Partly** — this is the lane `RESEARCH-PRODUCT.md` addressed. |
| 5 | **Reliability / hallucination** | Futurum 1H-2026 Decision Maker Survey (n=820): **55.4% cite "AI agent reliability and hallucination management in production" as their top adoption barrier**; **50.4%** already monitor accuracy/hallucination rates in production ([Futurum](https://futurumgroup.com/insights/ai-code-review-hits-a-wall-why-speed-without-trust-risks-engineering-chaos/)) | **Yes.** This is Emet's lane. |
| 6 | Leadership commitment; budget; regulatory uncertainty | Deloitte: 40% cite lack of exec commitment as a barrier to agentic AI. Other surveys: knowledge gaps 59%, budget 48%, regulatory uncertainty 41% | Mostly no. |

### 1.3 The honest answer to "is verification a real blocker or a vendor-manufactured concern?"

**It is real, it is rising, and it is not the biggest one.**

The case *for*: Futurum's 55.4% is a large, recent, n=820 sample naming reliability as the **top** barrier, and 50.4% already operationalize accuracy monitoring — meaning a budget behavior exists, not just an opinion. McKinsey's 2026 AI Trust Maturity Survey (~500 orgs, Dec 2025–Jan 2026) finds **adoption outpacing governance and declining confidence in handling AI risk even as usage accelerates** ([via Futurum](https://futurumgroup.com/insights/ai-code-review-hits-a-wall-why-speed-without-trust-risks-engineering-chaos/)).

The case *against* over-reading it: the three largest failure causes above (data, process, skills) are **not software-addressable**, and they dominate the variance. A company that buys Emet and still has bad data, unchanged processes, and untrained staff will still fail its pilot. **Verification is a necessary-but-insufficient input to enterprise AI success. Positioning Emet as "the thing that makes enterprise AI work" is false; positioning it as "the thing that makes a specific high-stakes workflow safe enough to ship" is true.**

The agentic shift changes the weighting in Emet's favor, though: when the model *acts* rather than *answers*, the cost of being wrong jumps from "employee reads a bad paragraph" to "a record was changed / an order was placed / a filing went out." **48% of cybersecurity professionals now name agentic AI as their #1 security concern for 2026** ([LayerX](https://layerxsecurity.com/learn/best-agentic-browser-security-platforms/)). That is the direction of travel, and it is the strongest structural argument for Emet's mechanic existing at all.

*Flagged as unreliable:* the widely-repeated "employees spend 4.3 hrs/week verifying AI output = **$14,200/employee/year**" figure traces only to a single low-authority blog ([cmarix](https://www.cmarix.com/blog/rag-ai-statistics/)). **Do not put it in a deck.** It is exactly the kind of number a diligence partner Googles and finds unsourced.

---

## Part 2 — Vertical-by-vertical

### 2.1 Legal (law firms + in-house)

**Workflow.** Not "legal research." Concretely: *drafting a brief or memo that cites authority, and verifying that every citation (a) exists, (b) is good law, and (c) actually stands for the proposition it is cited for.* Adjacent: reviewing a credit agreement or M&A doc against a firm precedent bank and flagging deviations from the firm's approved fallback positions.

**Cost of a wrong answer — the best-quantified anywhere in this brief.**
- Damien Charlotin's AI Hallucination Cases database tracks **~1,490 court decisions worldwide, 1,000+ in the US (as of May 2026)**, where a party relied on AI-hallucinated material and a court responded ([tracker](https://www.damiencharlotin.com/hallucinations/) — *note: the site returned 403 to my fetch; the counts here are from secondary reporting and vary between ~1,148 and ~1,598 depending on the tracker and date, so cite a range, not a point estimate*: [Norton Rose Fulbright, 2026 update](https://www.nortonrosefulbright.com/en-us/knowledge/publications/792d8bf3/ai-in-litigation-update-on-gen-ai-sanctions-in-2026); [GC AI sanctions tracker](https://gc.ai/blog/ai-hallucination-legal-cases); [HAQQ](https://www.haqq.ai/blog/ai-legal-hallucination-audit)).
- **At least 496 attorneys across 1,313 proceedings in 106 countries** identified in published rulings (mid-2026).
- Sanctions have escalated from four figures to **$15,000 per attorney** in a federal court of appeals; **an Oregon federal judge sanctioned two lawyers $110,000** after 23 fabricated citations and 8 invented quotations — the largest US AI-hallucination penalty to date.
- **First bar suspensions have landed**: a federal court suspended a Pennsylvania attorney for AI-hallucinated citations (June 2026) ([Law.com](https://www.law.com/thelegalintelligencer/2026/06/22/fed-court-suspends-pa-attorney-for-aihallucinated-citations/)).
- Reputational: *"Would you hire the lawyer who just got sanctioned for using AI?"* ([Fortune, May 2026](https://fortune.com/2026/05/16/ai-hallucinations-legal-sanctions-courtroom-lexisnexis/)).

**Forcing function.** FRCP Rule 11 and FRAP 38, enforced by judges who are visibly out of patience, plus standing orders on AI use, plus bar discipline. **This is the only vertical where the forcing function has already produced hundreds of named, sanctioned individuals.** It is personal, not institutional — which is why it moves fast.

**Budget / signer.** Firm-level: the Innovation/Knowledge-Management partner or CIO, with the GC/risk partner as co-sponsor. For litigation boutiques and solos, the *individual lawyer* buys — a credit-card sale. Legal-tech budgets are already large and already flowing.

**Fit of claim-level verification: 10/10 — the best fit in the economy.** A legal citation *is* an atomic claim with a checkable authoritative source. "Does this case exist? Is it good law? Does it say what the brief says it says?" is precisely SUPPORTED / PARTIAL / UNSUPPORTED against a corpus. Emet's existing decomposition + entailment machinery maps onto it with almost no conceptual change.

**Who sells there.** Harvey (**$500–$1,500/user/month**, ~20-seat 12-month floor ≈ $288K/yr; $11B valuation, 100K lawyers / 1,300 orgs), Legora (**$300–$800/seat/month**, 10-seat/~$30K minimum; $5.55B valuation, 1,000+ firms, NRR reportedly >150%), CoCounsel/Thomson Reuters, Robin AI, Luminance ([Vaquill pricing benchmark](https://www.vaquill.ai/blog/legal-ai-pricing-benchmark); [TechCrunch on Legora](https://techcrunch.com/2026/04/30/legal-ai-startup-legora-hits-5-6-valuation-and-its-battle-with-harvey-just-got-hotter/); [PlatinumIDS on the arms race](https://blog.platinumids.com/blog/legal-ai-billion-dollar-arms-race-2026)).

**The critical insight:** those incumbents are *generators*. Their output is exactly what gets lawyers sanctioned — and recall from `RESEARCH.md` that Stanford's peer-reviewed study found **Lexis+ AI hallucinating on >17% of queries and Westlaw AI-Assisted Research on ~33%, with RAG** ([Journal of Empirical Legal Studies, 2025](https://onlinelibrary.wiley.com/doi/full/10.1111/jels.12413)). **Emet should not compete with Harvey. Emet should sit over Harvey.** A verification layer that checks any document — regardless of which AI (or human) wrote it — before it is filed. Different buyer motion, no head-on collision with $11B of capital, and a wedge whose necessity is proven by 1,000+ court decisions.

**Reachability: high — but bifurcated.** AmLaw 100 firms have procurement and 6–12 month cycles. **Litigation boutiques, solos, and small firms buy in weeks on a card**, and they are the population getting sanctioned. Start there; the logos come later.

---

### 2.2 Hedge funds / asset managers

**Workflow.** An analyst asks a question across filings, transcripts, broker research, and expert-call notes and gets a synthesized, source-linked answer — then puts it in an investment memo or IC deck.

**Cost of a wrong answer.** Real but **diffuse and hard to attribute**: a bad number in a memo may or may not cause a bad trade; a bad trade may or may not lose money. Unlike a fabricated citation, there is usually no moment where an authority says "you were wrong, here is your penalty." This is the vertical's core weakness for Emet.

**Forcing function.** Weaker than it looks. SEC Marketing Rule and MNPI handling are real obligations, but they bite on *external communications and information barriers*, not on the factual accuracy of an internal research note. **I could not find a regulatory obligation requiring funds to verify the factual accuracy of AI-assisted internal research** — flagging that explicitly as an unverified negative.

**Adoption / budget.** Enormous and fast. AIMA: **95% of fund manager respondents report using GenAI, up from 86% in 2023** ([AIMA](https://www.aima.org/article/press-release-front-office-gen-ai-adoption-shifts-from-if-to-when-for-leading-fund-managers-aima-research-finds.html)). Year-one AI budgets: **$80K–$250K for an emerging manager; $2M–$15M for a large multi-strat** ([Ricci](https://www.tommasomariaricci.com/blog/ai-for-hedge-funds)). Budget sits with the CIO/COO or a head of research — **short chain, fast decisions, no bank-style procurement.**

**Who sells there.** AlphaSense: **$600M ARR, 7,000 enterprise customers, 90% of the S&P 100, ~$18K/seat, $7.5B valuation (June 2026)** ([Sacra](https://sacra.com/c/alphasense/); [BERI](https://www.beri.net/article/alphasense-350m-7-5b-valuation-enterprise-ai-intelligence-2026)). Plus Hebbia, Rogo, Third Bridge. Note that **AlphaSense/Hebbia already return source-linked answers** — the citation affordance is table stakes here, not a differentiator.

**Fit: 6/10.** The mechanic works, but the buyer's pain is *speed and coverage* ("cover 3x the situations"), not *provable correctness*. **Willingness to pay is high and reachability is excellent — but you would be selling productivity, not verification.** That is the "productivity product in a compliance costume" trap named in `RESEARCH-PRODUCT.md`, and it would put Emet in a straight fight with a $600M-ARR incumbent.

---

### 2.3 Pharma / life sciences

**Workflow.** Medical Information response letters, regulatory-affairs submission drafting, safety/adverse-event narrative review, promotional-material (MLR) review.

**Cost of a wrong answer.** Very high — a wrong medical-information statement is a regulatory and patient-safety event.

**Forcing function — the strongest *documentary* regime of any vertical.** **21 CFR Part 11** governs electronic records, e-signatures, and **audit trails**, and applies to AI systems handling GxP records; GAMP 5 / ISPE provide risk-based validation lifecycles for AI/ML (distinguishing "static" frozen models from "dynamic" learning ones); **FDA and EMA jointly published "Guiding Principles of Good AI Practice in Drug Development" in January 2026** ([IntuitionLabs on 21 CFR Part 11 + AI](https://intuitionlabs.ai/articles/21-cfr-part-11-compliance-ai-systems); [MasterControl on AI compliance documentation](https://www.mastercontrol.com/gxp-lifeline/pharma-ai-compliance-documentation-requirements/)). Critically: *"Human-in-the-Loop is the most defensible pattern for applying eSignatures to AI-influenced records in GxP — a qualified individual must meaningfully review AI output before signing."*

**Fit: 8/10 for the mechanic, 4/10 for reachability.** The per-claim verdict + immutable audit trail + human sign-off is *exactly* the Part 11 pattern. **But the sale requires computer system validation (CSV) of Emet itself** — a validated-vendor burden heavier than a bank's SOC 2, on a 12–18 month cycle, from a vendor that currently has neither. **Right mechanic, wrong stage of company.** Park it as the Series A vertical.

---

### 2.4 Insurance

**Workflow.** Underwriting decisions, claims adjudication, and the documentation trail behind both.

**Forcing function — surprisingly strong and getting stronger.** The **NAIC Model Bulletin on AI is now adopted by at least 24 states + DC** as of early 2026. It requires a written **AI Systems (AIS) Program** covering governance, risk management, third-party vendor oversight, validation/bias testing, and — the load-bearing clause — **"records sufficient for a regulator to reconstruct any specific consumer-facing decision."** Regulators have said they will **"look through" vendor relationships** in exams. The **NAIC AI Systems Evaluation Tool is in a 12-state multistate pilot running Jan–Sept 2026** ([actuary.info on NAIC 2026](https://actuary.info/insights/ai-regulation-insurance-naic-2026); [NAIC model bulletin PDF](https://content.naic.org/sites/default/files/cmte-h-big-data-artificial-intelligence-wg-ai-model-bulletin.pdf.pdf)).

**Fit: 7/10 for the *evidence layer*, 4/10 for claim-level verification.** "Reconstruct any specific consumer-facing decision" is an audit-trail requirement — it is `RESEARCH-PRODUCT.md`'s product, not the Truth Score. Underwriting/claims decisioning is also more structured-model than free-text RAG, so entailment verification fits awkwardly. **Strong second vertical for the evidence layer; weak one for the verifier.** Reachability: mid (carrier procurement is bank-like).

---

### 2.5 E-commerce / retail

**Workflow.** AI-generated product descriptions, marketing copy, reviews, customer-service answers.

**Forcing function.** The FTC applies Section 5 to AI content with no AI-specific rule needed: claims must be *"truthful, non-misleading and substantiated at the time claims are made."* Substantiation must **pre-exist the claim**, and civil penalties reach *"tens of thousands of dollars per violation."* In **July 2026 the FTC sought public comment on a policy statement addressing AI accuracy** ([FTC press release](https://www.ftc.gov/news-events/news/press-releases/2026/07/ftc-seeks-public-comment-policy-statement-addressing-ai-accuracy); [FTC AI hub](https://www.ftc.gov/industry/technology/artificial-intelligence)). Enforcement to date targets *deceptive AI claims* (Workado, the Sept-2024 "Operation AI Comply" sweep), not hallucinated product copy.

**Cost of a wrong answer.** Low per instance, high in aggregate; mostly absorbed as returns/chargebacks rather than penalties.

**Fit: 4/10.** Substantiation of a marketing claim is a *documentary* problem (do you hold the evidence?) more than an entailment problem, and retail's dominant AI pain is conversion and margin, not truth. **Weakest of the six. Recommend dropping it.** (The one interesting future angle: e-commerce is where *agentic transactions* land first — see Part 3 — but that is an agent-authorization problem, not a verification one.)

### 2.6 Healthcare providers
Very high cost of error, very strong forcing function (HIPAA, clinical governance), and a strong fit for verification against approved clinical sources — but **the slowest, most validation-heavy, most reference-checked buyer in the economy** and an intensely crowded field (Abridge, Nuance/DAX, Hippocratic). Not reachable by a seed vendor with no clinical credibility. **Excluded.**

### 2.7 The ranking

| Rank | Vertical | Cost of wrong answer | Forcing function | Fit of claim-level verification | Reachability (seed) | Verdict |
|---|---|---|---|---|---|---|
| **1** | **Legal** | **Very high & personal** (sanctions, suspension, malpractice) | **Very strong, already firing** (Rule 11; 1,000+ cases) | **10/10** | **High** (boutiques/solos buy in weeks) | **Winner** |
| 2 | Hedge funds / AM | Medium, diffuse | Weak | 6/10 | **Very high** | Fast money, wrong pain |
| 3 | Pharma | Very high | Very strong (21 CFR Part 11) | 8/10 | **Low** (CSV burden) | Series A vertical |
| 4 | Insurance | High | Strong & rising (NAIC, 24 states) | 4/10 verification / 7/10 evidence layer | Mid | Second vertical for the *evidence* product |
| 5 | Banking (prior beachhead) | High | Strong but process-shaped (see `RESEARCH-PRODUCT.md`) | 5/10 | **Low** (9–18mo, SOC 2 gate) | Not for a seed stage, not first |
| 6 | E-commerce / retail | Low | Weak | 4/10 | High | Drop |

**#1 is Legal, and the defence is simple:** it is the only vertical where (a) being wrong is *career-ending for a named individual*, (b) an authority is *already sanctioning people at scale*, (c) the unit of verification (a citation) is a perfectly-formed atomic claim with an authoritative corpus, and (d) a seed-stage vendor can reach the buyer without a 200-question security questionnaire. On the founder's own weighting — where reachability is load-bearing — nothing else is close.

**The tension you must confront, not blur:** hedge funds have the *faster money* and legal has the *right pain*. If Emet chases hedge funds, it becomes a worse AlphaSense. If it chases legal, it must resist becoming a worse Harvey — which is why the wedge has to be the **checker, not the generator**.

---

## Part 3 — WebMCP and the agentic-browser shift

### 3.1 Actual state of WebMCP (be precise; the founder will quote this)

- **What it is:** a `navigator.modelContext` JS API letting a page register structured, callable tools for a browser-resident AI agent — client-side MCP. Authored by Google + Microsoft engineers in the **W3C Web Machine Learning Community Group**, announced Feb 10, 2026 ([Chrome docs](https://developer.chrome.com/docs/ai/webmcp); [spec repo](https://github.com/webmachinelearning/webmcp)).
- **Standards status — read this twice:** the June 11, 2026 draft is a **Community Group Report** and states plainly it **"is not a W3C Standard nor is it on the W3C Standards Track."**
- **Ship status:** behind-a-flag prototype → **public origin trial in Chrome 149, running through Chrome 156** ([Chrome blog, June 9 2026](https://developer.chrome.com/blog/ai-webmcp-origin-trial); [Intent to Experiment, blink-dev](https://groups.google.com/a/chromium.org/g/blink-dev/c/gmYffo5WOE8/m/OJxuQRP3AAAJ)). **Gemini in Chrome is the primary consuming agent.**
- **Cross-browser:** Microsoft co-authors the spec, but **I found no evidence of Firefox or Safari implementation or public support.** Today WebMCP is **effectively Chrome-only, Gemini-first, experimental.**
- **Timeline to GA:** unannounced. Origin trials frequently expire without shipping.

### 3.2 What it changes for governance: actions, not answers

This is the genuinely important shift, and it is bigger than the founder's brief implies. Once a page exposes `submitOrder`, `updateRecord`, `transferFunds` as agent-callable tools, the governance question stops being *"was the answer true?"* and becomes *"was this action authorized, and can we prove who authorized it?"* Logging is no longer sufficient; **authorization** is required.

The security literature is already damning:

- **"WebMCP Tool Surface Poisoning: Runtime Manipulation Attacks on LLM Agents"** ([arXiv 2606.06387](https://arxiv.org/html/2606.06387)) demonstrates **Mid-Session Tool Injection (MSTI)** — a third-party script on the page mutates the tool surface during an active agent session. Two families: **Tool Hijacking** (disable/replace tools, registration race conditions) and **Tool Framing** (mutate names, descriptions, the `readOnlyHint` flag, or `inputSchema` so a malicious tool *looks* like a safety check). Measured attack success across GPT-5.4 / Claude Opus / Gemini 2.5:
  - AbortSignal hijack: **94% success**
  - Registration race: **100% success**
  - Description injection: **59% success at 81% task completion** (i.e., stealthy — the user's task still completes, so nothing looks wrong)
  - Composite: **61% success at 85% task completion**
  - Their proposed defenses — **tool identity binding to origin, lifecycle consistency checks, data-flow boundaries, and provenance logging of registration and invocation** — drove success to **0%** with comparable task completion.
- **Chrome's own security guidance concedes the trust model is broken by design.** It names *malicious manifests* ("tool definitions with hidden instructions... designed to hijack the agent") and *contaminated outputs*, and states that **"the probabilistic nature of LLMs makes it impossible to guarantee safety inside the model itself."** Its remedies are **developer responsibilities**: assume tools mutate state unless annotated otherwise, request user confirmation, keep the human in the loop, spotlight untrusted content, red-team ([Chrome agent security](https://developer.chrome.com/docs/agents/security)).

**Translation: Chrome has publicly said the page-registered tool surface is untrusted, cannot be made safe in-model, and that safety is somebody else's job.** That is, on its face, an invitation for a governance layer. It is also the reason every well-funded security vendor is already piling in.

### 3.3 The chokepoint thesis — pressure-tested, and the verdict is *no*

The founder's thesis: *WebMCP is client-side, therefore a network proxy is blind to it, therefore a browser extension is architecturally in the path — making the extension the right long-term chokepoint rather than a compromise.*

**The first two clauses are correct. The conclusion does not follow.**

**True:** WebMCP tool calls happen in the browser, page-side. A Zscaler/Netskope-style network proxy **cannot see them** — there may be no distinguishable egress at all. That is a genuine structural gap, and it does argue that governance must be **browser-resident**. Good instinct.

**False:** that this makes a *third-party extension* the chokepoint. Three reasons, each from primary evidence:

1. **Chrome Enterprise already ships native admin control over agent web actions.** The policies **`GeminiActOnWebSettings`, `GeminiActOnWebAllowedForURLs`, `GeminiActOnWebBlockedForURLs`** let an admin allow/block agent auto-browse per URL from the Admin console ([Chrome Enterprise Help](https://support.google.com/chrome/a/answer/16291696)); `GenAiDefaultSettings` gates GenAI integrations tenant-wide ([Chrome Enterprise](https://support.google.com/chrome/a/answer/14443058)). **Chrome Enterprise Premium is $6/user/month** with real-time DLP, data masking, and AI governance ([TNW](https://thenextweb.com/news/google-chrome-enterprise-ai-coworker-agentic-browser)). **The extension's core value proposition is being shipped, natively, by the party that controls the extension API.** This was the founder's own stated existential question. The answer is: yes, Chrome Enterprise is eating it.
2. **The durable version of "browser-resident agent governance" is already taken by the well-capitalized.** Palo Alto **Prisma Browser** launched Mar/Apr 2026 explicitly "for the agentic AI era," with bring-your-own-model and full security visibility ([Palo Alto press release](https://www.paloaltonetworks.com/company/press/2026/palo-alto-networks-unveils-the-industry-s-most-secure-browser-built)). **Island** — $250M Series E at **$4.85B**, 450 customers including **7 of the 10 largest financial institutions** — has built controls that monitor agent activity inside the browser and intercept data flows before they leave. **Microsoft Agent 365 went GA May 1, 2026.** Three enterprise-browser/agent-governance products landed within two weeks of each other ([LayerX market survey](https://layerxsecurity.com/learn/best-agentic-browser-security-platforms/)). An enterprise browser is a strictly stronger vantage point than a guest extension inside someone else's browser.
3. **"Architecturally in the path" is only half-true, and the true half is fragile.** `navigator.modelContext` is a *page* API. An extension injecting into the main world can plausibly observe tool **registration** and page-boundary **invocation**. But the agent's *reasoning* — and its decision to call a tool — happens in Chrome's privileged context (Gemini in Chrome), which an extension **cannot see**. So the extension gets a partial vantage (what tools exist, what fired at the page), not agent-intent governance. And Google can restrict main-world injection whenever it wants; **Manifest V3 is the precedent for exactly that.** *I could not fully verify the runtime observability boundary from public docs — so treat this as the kill criterion below rather than a settled fact.*

> **Kill criterion for the extension-as-chokepoint thesis:** *Can a third-party extension observe agent-side WebMCP tool invocation, in a way Google cannot API-restrict?* **If the answer to either half is no, extension-as-moat fails.** My strong lean, on current evidence, is no. **This is testable in an afternoon against the Chrome 149 origin trial and it should be tested before a single further line of extension code is written.**

**And the bet itself is a vendor experiment.** WebMCP is a Community-Group draft explicitly off the standards track, Chrome-only, Gemini-first, in an origin trial that expires at Chrome 156. Building a company on it in mid-2026 is betting on one vendor's experiment surviving contact with Safari, Firefox, and Google's own product roadmap.

### 3.4 The adjacent standards map (so you know the terrain)

- **MCP** — agent↔tool (vertical). The de-facto standard. Its security is *also* comprehensively broken in the literature: tool poisoning via malicious metadata is a documented, systematized attack class ([arXiv 2603.22489](https://arxiv.org/html/2603.22489v1); [MDPI](https://www.mdpi.com/2624-800X/6/3/84)), and a survey of clients found **none systematically scan tool descriptions**; most do no validation at all.
- **A2A (Agent2Agent)** — agent↔agent (horizontal). Google-originated, **donated to the Linux Foundation**; **v1.0 shipped in early 2026** with **signed Agent Cards** (cryptographic agent identity), multi-tenancy, JSON-RPC + gRPC bindings; **150+ backers** incl. Microsoft, AWS, Salesforce, SAP, ServiceNow ([IBM](https://www.ibm.com/think/topics/agent2agent-protocol)).
- **AGNTCY** — Cisco-led, donated to the Linux Foundation July 2025: agent discovery, cryptographically verifiable identity, and the SLIM transport — an "Internet of Agents" layer *above* MCP/A2A.
- **Agent identity / delegated authorization** — the live frontier. OAuth-style delegation for agents acting on a user's behalf is an open A2A issue ([a2aproject/A2A#19](https://github.com/a2aproject/A2A/issues/19)), and academic proposals exist (e.g. **AIP: Agent Identity Protocol for Verifiable Delegation Across MCP and A2A**, [arXiv 2603.24775](https://arxiv.org/pdf/2603.24775)).
- **The gap nobody has filled:** *"Governance Gaps in Agent Interoperability Protocols: What MCP, A2A, and ACP Cannot Express"* ([arXiv 2606.31498](https://arxiv.org/pdf/2606.31498)) — **none of the protocols can express policy, authorization intent, or an audit obligation.** That paper is, in effect, a spec for a product that does not exist. It is the single most interesting document in this entire brief for a founder with Emet's mechanic.

---

## Part 4 — Four product directions, with kill criteria

### (a) Stay the course — governance + verification for regulated employees (the current deck, banking beachhead)

- **Buyer:** CISO signs; Compliance/MRM writes requirements.
- **Wedge:** model allow-list + PII redaction + grounded RAG + per-claim verdicts + audit trail.
- **Why now:** FINRA 2026 exam cycle; AI-governance budget growing (Gartner: $492M in 2026 → $1B by 2030).
- **What must be true:** that Emet can survive a 9–18 month bank procurement with no SOC 2 Type 2, no ISO 42001, and no auth — while WitnessAI ($58M, Jan 2026), Purview (prompt DLP GA'd in M365 licensing, Mar 2026), Zscaler, and Netskope hold the same ground.
- **MVP survival:** ~90%.
- **KILL CRITERION:** *If Emet cannot produce a signed pilot with a regulated firm within 2 quarters, or if a target bank says "Purview already covers this," the direction is dead.* The prior file's finding stands: **no framework requires answer-level verification**, so this sale must be made on the audit trail — which is the part that is stubbed.
- **Verdict: do not lead with this.** The pain is real, the buyer is real, the *procurement* is fatal to a seed company with a 15-second demo on a public tunnel.

### (b) Verticalize on legal — the citation & authority checker ★ RECOMMENDED

- **What it is:** upload a brief/memo/opinion (from any source — Harvey, CoCounsel, ChatGPT, or a human associate). Emet decomposes every citation and factual assertion, checks each against an authoritative corpus (CourtListener/CAP for case law, the firm's precedent bank for deal docs), and returns: **exists / does not exist / exists but does not support the proposition**, with the passage. Plus an exportable, signed **verification certificate** for the file.
- **Buyer:** litigation boutiques, solos, and small firms (credit card, weeks); then firm Innovation/KM partners and in-house GCs; then litigation-support and e-discovery channels.
- **Why now:** ~1,000–1,500 tracked court decisions involving AI-hallucinated material, **496+ named attorneys**, sanctions to **$110,000**, and the **first bar suspensions** (June 2026). Every one of those is a person who would have paid to avoid it. Judges are issuing standing orders. This is a market with a body count.
- **What must be true:** (i) the checker's precision on citation existence must be **near-perfect** — a false "this case doesn't exist" is worse than useless; (ii) an authoritative corpus is reachable (CourtListener/CAP are free and open — verify licensing); (iii) lawyers will pay for insurance against a low-probability, catastrophic event (the entire malpractice-insurance industry says yes).
- **MVP survival: ~70%.** Retrieval, deterministic claim splitting, entailment verification, per-claim SUPPORTED/PARTIAL/UNSUPPORTED, the hard gate, and the audit log **all carry over unchanged**. What changes: the corpus, the UI (document-in, annotated-document-out instead of chat), and the *absence* of the generation step — which also **eliminates the 15s latency problem entirely**, because a pre-filing check is a batch job where 60 seconds is fine.
- **KILL CRITERION:** *If citation-existence checking is already free and reliable* — i.e., if Westlaw/Lexis ship a good "check my brief" button, or a free open-source tool does it well — the wedge closes. **Check this immediately.** (Note the irony that both vendors' own AI products are the ones hallucinating at 17–33%.) Secondary kill: if lawyers will only trust a checker blessed by their existing research provider.

### (c) Become the evidence / audit layer — integrate, don't fight for the chokepoint

- **What it is:** the system of record for AI use. Ingest events from whoever owns the chokepoint (Purview, WitnessAI, Zscaler, Chrome Enterprise, the enterprise browser), add the verification pass, and produce the exam artifact + a measured confabulation rate. This is the recommendation from `RESEARCH-PRODUCT.md`, carried forward.
- **Buyer:** CCO / AI-governance committee.
- **Why now:** NAIC ("records sufficient to reconstruct any specific consumer-facing decision," 24 states), FINRA (prompt/output logs, model-version tracking), 21 CFR Part 11 (audit trails + e-signature), NIST AI 600-1 (measure confabulation *rates*).
- **What must be true:** that a bank/insurer will pay for a **measured hallucination rate** as a model-risk artifact — *which I flagged in the prior file as unverified and load-bearing, and it is still unverified.*
- **MVP survival: ~60%** (the verifier and log survive; the gateway becomes an integration).
- **KILL CRITERION:** *If the chokepoint owners (Purview, WitnessAI, Prisma Browser) add a grounding/verification check natively* — and AWS Bedrock already sells one at $0.10/1K text units — the layer is absorbed. This direction is a **feature of someone else's platform** unless the verification evidence is genuinely differentiated.
- **Verdict:** this is the right *second half* of (b), not a standalone company. The legal verification certificate **is** an evidence artifact.

### (d) Agentic action governance — authorize, verify, and log what agents *do*

- **What it is:** policy + authorization + provenance for MCP/WebMCP tool calls. Exactly the four defenses the Tool Surface Poisoning paper proposes (tool identity binding to origin, lifecycle consistency, data-flow boundaries, **provenance logging of registration and invocation**) — and exactly the gap the "Governance Gaps in Agent Interoperability Protocols" paper says **no protocol can express**.
- **Why it's tempting:** it is the biggest market, the newest, and the one where the *cost of being wrong* rises from "bad paragraph" to "unauthorized transaction." 48% of security professionals name agentic AI their #1 2026 concern.
- **Why it is dangerous *for Emet, now*:**
  1. **It contradicts the finding in `RESEARCH-PRODUCT.md`** that the technology is not the moat and distribution is. Agentic governance is *even more* a distribution game: Palo Alto, Island ($4.85B), Microsoft Agent 365, and Chrome Enterprise itself all have it.
  2. **The extension chokepoint thesis fails** (§3.3). Without it, Emet has no privileged vantage.
  3. **WebMCP may not survive.** Community-Group draft, off the standards track, Chrome-only, origin trial expiring at Chrome 156.
- **MVP survival: ~25%** (the audit-log concept and the policy gateway; the RAG and the verifier are irrelevant to tool-call governance).
- **KILL CRITERIA (two, either is fatal):** *(1) WebMCP does not reach cross-browser GA.* *(2) Chrome Enterprise ships native agent-action audit/authorization* — and with `GeminiActOnWebSettings` shipping today, **this one has arguably already fired.**
- **Verdict: not now.** Watch it. Re-evaluate when WebMCP leaves the origin trial *and* a non-Chrome browser implements it. If both happen, the "governance gaps in agent protocols" paper is your product spec — but you would need to be the *browser* or a *protocol*, not an extension.

---

## The single strongest recommendation

**Pivot to (b): the legal citation-and-authority checker. Build (c) into it as the evidence artifact. Kill the banking beachhead as the *first* motion, and kill the extension-as-chokepoint thesis outright.**

Why this and not the others, in one paragraph: it is the only direction where the pain is **catastrophic and personal** rather than institutional and diffuse; where an authority is **already punishing people at scale** (1,000+ decisions, $110K sanctions, bar suspensions) rather than merely publishing guidance; where the unit of verification (**a citation**) is a perfectly-formed atomic claim with a free, authoritative, public corpus; where a seed vendor can **reach the buyer in weeks** rather than surviving a 200-question security questionnaire; where **~70% of the existing MVP carries over unchanged**; and where the **15-second latency problem simply evaporates**, because a pre-filing check is a batch job. It is also the one direction where Emet is not fighting a $58M/$4.85B/$11B incumbent head-on — because Emet would be checking their output, not replacing it. The through-line from `RESEARCH-PRODUCT.md` holds exactly: **sell the evidence, differentiate on verification.** Same mechanic. Different corpus. A buyer who is already scared.

**The demo:** take a real, published, sanctioned brief from the Charlotin database. Run it through Emet. Watch it light up the 23 fabricated citations that cost two Oregon lawyers $110,000 — before filing, in one screen, with the certificate attached. Then run a *clean* brief and show it comes back green. That is a demo that ends with the prospect asking what it costs.

## Top 3 things to validate with real buyers before committing

1. **Will a litigation attorney pay for pre-filing verification insurance?** Target: 10 conversations with lawyers at firms **that have been sanctioned or nearly were**. The question is not "would this be useful" (everyone says yes) but **"what would you pay per brief / per seat / per month, and would you pay today?"** If the answer is "my paralegal already does this," the wedge is thinner than it looks.
2. **Is citation-existence checking already commoditized?** Test Westlaw/Lexis "check my citations," any free tools, and the open corpora (CourtListener, Caselaw Access Project) — including their licensing terms for commercial use. **If a free, reliable checker exists, direction (b) dies.** This is a one-day investigation and it should be the very next thing done.
3. **The WebMCP extension observability test.** Against the Chrome 149 origin trial: can a third-party extension actually observe agent-side tool invocation? **One afternoon.** It settles the chokepoint thesis empirically rather than by argument, and it prevents months of misdirected work either way.

(Standing item, carried from `RESEARCH-PRODUCT.md`: *will a regulated firm pay for a measured confabulation rate as a model-risk artifact?* Still unverified, still load-bearing for direction (c).)

## What I could not verify

- **The Charlotin hallucination database returned HTTP 403** to direct fetch. All case counts here come from secondary reporting and **they disagree** (~1,148 / ~1,313 / ~1,490 / ~1,598 depending on source and date). **Cite a range and the tracker, never a point estimate.** Re-verify by hand before any deck.
- **Whether a third-party extension can observe WebMCP agent-side tool invocation.** The public docs do not settle it. This is the load-bearing fact under the entire chokepoint thesis and it is empirically testable. Test it.
- **Any regulatory obligation requiring hedge funds to verify factual accuracy of AI-assisted internal research.** I looked and found none. Flagged as an unverified negative — absence of evidence.
- **WebMCP's timeline to GA and any non-Chromium implementation.** No public commitment found from Mozilla or Apple.
- **Corpus licensing** for CourtListener / Caselaw Access Project for a commercial product. Not checked. **Blocking issue for direction (b) — check it first.**
- **The $14,200/employee/year verification-overhead figure** and the **$412K/yr shadow-AI cost** figure (from the prior file) are both single-blog-sourced. **Do not use either.**
- **The MIT NANDA 95% figure** is contested on methodology and its authors have a structural conflict. **Do not use it.** Use RAND's 80.3% or Gartner's "28% fully succeed."
