# Emet AI — External Research Brief (July 2026)

Researched 2026-07-14 against current web sources. Every substantive claim carries a URL. Where a number could not be independently confirmed, that is said explicitly.

---

## PART 1 — Bottlenecks, ranked

### 1.1 Ranking (most blocking first)

1. **Infrastructure / rate limits** — the product cannot be shown to two people at once. Solvable this week for tens of dollars.
2. **Latency** — 15s vs. a deck promise of +250ms. Partially solvable (to ~2–4s perceived) with provider change + streaming + parallel verification; the +250ms number itself is not defensible for LLM-judge verification (see 1.3).
3. **Verifier quality & trust** — the whole product is the gate; today the gate is an un-benchmarked general-purpose Llama-8B judge. Research strongly suggests a fine-tuned small verifier is the right architecture, but Emet hasn't adopted one or measured the one it has.
4. **Calibration of the Truth Score** — a hand-weighted 0–100 number invites false precision and will be attacked in diligence.
5. **Absence of an eval harness** — no way to prove any of the above to a CISO.
6. **Product basics** (auth, persistence, metering) — table stakes, but they don't block the demo the way 1–2 do.

### 1.2 Infrastructure: getting off the NVIDIA free tier

- **NVIDIA NIM free API** is explicitly not for production: ~40 RPM baseline, 429s beyond that, and NVIDIA's terms define any real end-user usage as requiring NVIDIA AI Enterprise ([decodethefuture.org NIM pricing guide](https://decodethefuture.org/en/nvidia-nim-api-pricing-limits-guide/)). This matches the team's observed behavior exactly.
- **Groq** is the pragmatic move for the demo: Llama 3.3 70B at **$0.59/$0.79 per 1M tokens in/out**, ~330 tok/s output, sub-second TTFT, and a self-serve **Developer tier with ~1,000 RPM and 250–300K TPM** ([Groq rate limits docs](https://console.groq.com/docs/rate-limits); [morphllm Fireworks-vs-Groq](https://www.morphllm.com/comparisons/fireworks-vs-groq); [Artificial Analysis Llama 3.3 70B providers](https://artificialanalysis.ai/models/llama-3-3-instruct-70b/providers)).
- **Fireworks**: ~$0.90/1M for 70B-class, spend-gated tiers ($50 → $500 → $5K/mo), hard 6,000 RPM ceiling ([Fireworks pricing](https://fireworks.ai/pricing); [Fireworks account quotas](https://docs.fireworks.ai/guides/quotas_usage/account-quotas)).
- **Together**: ~$0.88–0.90/1M for 70B; serverless limits scale with traffic, dedicated endpoints for guarantees ([morphllm Fireworks-vs-Together](https://www.morphllm.com/comparisons/fireworks-vs-together)).
- **DeepInfra** is the cost floor at **$0.23/$0.40 per 1M** for Llama 3.3 70B — 3–4x cheaper than Together/Fireworks — at lower speed ([AI Pricing Guru Meta pricing](https://www.aipricing.guru/meta-pricing/)).
- **Bedrock** matters later for the enterprise story (VPC, compliance posture, and its Guardrails features — see Part 2), not for demo speed.

**Verdict:** Groq Developer tier for generation (fastest TTFT + throughput, trivial migration since it's OpenAI-compatible), plus a small verifier either on Groq (Llama-3.1-8B-instant at ~$0.05/1M) or self-hosted MiniCheck. Cost to run a heavy demo week is single-digit dollars.

- Latency context: on Llama 3.3 70B the lowest TTFT providers are Google Vertex (~0.65s), Groq (~0.95s); Cerebras runs Llama-4-70B-class at ~0.16s TTFT / 520 TPS ([digitalapplied latency benchmarks 2026](https://www.digitalapplied.com/blog/ai-model-latency-benchmarks-2026-ttft-throughput); [Artificial Analysis](https://artificialanalysis.ai/models/llama-3-3-instruct-70b/providers)). Also note **P95 ≈ 2.1× P50** across providers in 2026 tests — SLOs should be quoted at P95, not P50 ([same source](https://www.digitalapplied.com/blog/ai-model-latency-benchmarks-2026-ttft-throughput)).

### 1.3 Latency: is "+250ms p50 added latency" credible?

Short answer: **not for claim-decomposition + LLM-judge verification; yes (roughly) for an encoder/NLI-class check, and the honest framing is "zero perceived added latency via streaming + a score that lands ~1–2s after the answer."**

What current sources support:

- Guardrail latency is bimodal by architecture: regex = microseconds, **neural classifiers = tens–hundreds of ms, LLM-as-judge = seconds** ([leanware LLM guardrails 2025](https://leanware.co/insights/llm-guardrails); [BudEcosystem on guardrail latency](https://blog.budecosystem.com/reinventing-guardrails-part-1-why-performance-latency-and-safety-need-a-new-equation/)).
- **Vectara HHEM-2.1-Open** (encoder-based): <600MB RAM, ~**1.5s for a 2K-token input on a CPU** — so a few hundred ms on GPU is plausible for whole-answer scoring ([HF model card](https://huggingface.co/vectara/hallucination_evaluation_model)).
- **MiniCheck-class models**: >**500 docs/min on a single A6000** ([Bespoke-MiniCheck-7B card](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B)) — i.e., ~120ms/claim-document check amortized; a 5–8-claim answer verifies in well under a second on one GPU, and claim checks are embarrassingly parallel.
- A published decomposition step using a **300M-param model costs <50ms** on average ([ACM 2025 RAG-guardrails paper via search](https://dl.acm.org/doi/full/10.1145/3783862.3783896)).
- One vendor-adjacent claim of "97% detection under 200ms" exists but comes from a low-authority blog and should not be repeated without testing ([swiftflutter guide](https://swiftflutter.com/reducing-ai-hallucinations-12-guardrails-that-cut-risk-immediately)); NeMo Guardrails overhead is usually quoted "<500ms."
- Lasso Security markets **sub-50ms classification** for its guardrails — but that is safety classification, not claim-level entailment ([appsecsanta Lasso review](https://appsecsanta.com/lasso-security)).
- Speculative/parallel verification is an active research area (verify-while-draft, semantic-span verification at 1.3–4.3× speedup) but it's inference-engine-level work, not something Emet should build ([Parallel Prefix Verification](https://arxiv.org/pdf/2605.04263); [Sherlock agentic verification](https://arxiv.org/pdf/2511.00330)).

**The achievable 2026 architecture** (all off-the-shelf):
1. Stream the generation token-by-token (Groq: ~1s TTFT, answer complete in ~2–4s for a few hundred tokens).
2. Split claims deterministically as sentences arrive (Emet already does deterministic splitting — keep it; it fixed the score-variance bug).
3. Fire claim-vs-source entailment checks **in parallel, during streaming**, on a MiniCheck/HHEM-class verifier.
4. Attach badge + score ~0.5–1.5s after the last token.

Perceived added latency ≈ 0; wall-clock verification overhead ≈ 0.5–1.5s p50. **Rewrite the deck target as "score attaches within ~1s of the final token; zero added time-to-first-token"** — that is defensible; a blanket "+250ms p50" for decompose-then-judge on a second LLM is not, and a technical diligence reviewer who has run LLM-judge pipelines will call it out. The **+12% verification cost** target, by contrast, is *credible*: an 8B/encoder verifier at $0.05–0.10/1M tokens against a 70B generator at $0.59–0.90/1M is comfortably under 12% even checking every claim.

### 1.4 Verification quality: can a small model be the gate?

**Yes — this is the best-supported finding in this brief — but only a *fine-tuned verifier*, not a general 8B model with a JSON prompt.** Emet's current Llama-3.1-8B-as-judge is the weakest defensible configuration.

Published numbers:

- **MiniCheck (EMNLP 2024, still SOTA-family in 2026):** MiniCheck-Flan-T5-Large (770M) "reaches GPT-4 performance" at fact-checking and is "**400x cheaper**" — the 400x figure is the paper/repo's own claim for the 770M variant vs GPT-4 API pricing; the leaderboard blog quantifies it as "**as much as $100 with GPT-4, as little as $1 with small on-prem models**" for checking the benchmark ([MiniCheck GitHub](https://github.com/Liyan06/MiniCheck); [LLM-AggreFact blog](https://llm-aggrefact.github.io/blog)). **Bespoke-MiniCheck-7B is the top scorer on LLM-AggreFact** (11 human-annotated fact-checking datasets), outperforming GPT-4o and Mistral-Large 2 ([leaderboard blog](https://llm-aggrefact.github.io/blog); [Bespoke card](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B)). *Caveat I could not resolve: the exact balanced-accuracy figures (commonly cited as ~77% avg for Bespoke-7B vs ~76% GPT-4o) are on the interactive leaderboard, which I could not extract numerically — verify at [llm-aggrefact.github.io](https://llm-aggrefact.github.io) before putting a number in the deck.* **License warning: Bespoke-MiniCheck-7B is CC BY-NC 4.0 — commercial use requires a license from Bespoke Labs** ([model card](https://huggingface.co/bespokelabs/Bespoke-MiniCheck-7B)). MiniCheck-Flan-T5-Large is the safer starting point; check its license header before shipping.
- **Patronus Lynx:** Lynx-70B beat GPT-4o by ~1% average accuracy on HaluBench (15K samples incl. **finance and medicine**); Lynx-8B beat GPT-3.5 by 24.5% and Claude-3-Sonnet by 8.6% ([Patronus announcement](https://www.patronus.ai/announcements/patronus-ai-launches-lynx-state-of-the-art-open-source-hallucination-detection-model); [VentureBeat](https://venturebeat.com/ai/meet-patronus-ais-lynx-the-open-source-bullshit-detector-outsmarting-gpt-4)).
- **Vectara HHEM-2.1** beats GPT-3.5-Turbo and GPT-4 at hallucination detection per Vectara ([Vectara blog](https://www.vectara.com/blog/hhem-2-1-a-better-hallucination-detection-model)) — but an independent benchmark put **HHEM-2.1-Open at only 67.1% average accuracy / 62.7% F1** across diverse benchmarks ([Vectara's own commercial-vs-open-source deep dive](https://www.vectara.com/blog/hallucination-detection-commercial-vs-open-source-a-deep-dive)). Lesson: open encoder checkers are fast but measurably weaker out-of-domain than fine-tuned 7B checkers.
- Benchmark literature (AggreFact, RAGTruth, TofuEval, FaithBench) "consistently shows **smaller, fine-tuned detection models perform competitively with or even outperform LLM-based evaluation**" ([Rethinking Evaluation for LLM Hallucination Detection](https://arxiv.org/html/2605.11330)).
- Best current frontier reference point: GPT-5-class + RAG reached **83.6% balanced accuracy / 73.5 hallucination-F1** on unfaithfulness detection — i.e., even the best verifiers are ~80–85% creatures, not 99% ([Gray Zone of Faithfulness](https://arxiv.org/pdf/2510.21118)).

**Implications for Emet:**
1. Swap the generic Llama-8B judge for **MiniCheck-Flan-T5-Large (770M) or a licensed Bespoke-MiniCheck-7B** as the entailment engine; optionally keep an 8B LLM only for claim *labeling explanations*, not the verdict.
2. Be honest that the gate itself is ~75–85% accurate at claim level. The design already handles this correctly in spirit — a hard cap that is "never averaged away" is a selective-prediction policy — but the marketing must say "flags for human review," not "guarantees truth."
3. The "400x cheaper than GPT-4, GPT-4-level accuracy" claim **checks out for MiniCheck-Flan-T5-Large specifically** (per its authors and leaderboard positioning), with the caveats above.

### 1.5 Calibration: is a single 0–100 Truth Score defensible?

The literature says no — not as currently constructed.

- Calibration means "among answers scored p, fraction ~p are correct" ([Confidence Calibration in LLMs](https://www.emergentmind.com/topics/confidence-calibration-in-llms)). Emet's score is a **hand-picked weighted sum (0.55/0.20/0.15/0.10) with hand-picked caps (55, 40)** — none of it is fit to outcome data, so the number has no probabilistic meaning. A quant at a bank (whose day job is SR 11-7-style model validation) will ask "what does 72 mean?" and there is no answer.
- LLM-judge composite metrics correlate poorly with humans: RAGAS-style metrics achieved a harmonic-mean correlation of only **0.55** with human evaluation, and LLM judges carry documented position/verbosity/self-enhancement biases ([Case-Aware LLM-as-a-Judge](https://arxiv.org/html/2602.20379v1)).
- The selective-prediction literature frames the right product: **abstain/flag on uncertain outputs, optimize the risk–coverage tradeoff**, and report error on the accepted set ([SelectLLM](https://openreview.net/forum?id=JJPAy8mvrQ); [Trust but Verify: prover-verifier selective prediction](https://arxiv.org/pdf/2605.25133)).
- Precedents: Cleanlab TLM ships a 0–1 trustworthiness score but pairs it with threshold-based routing, not a standalone number ([Cleanlab TLM docs](https://help.cleanlab.ai/tlm/)); Bedrock's grounding check exposes a **threshold you set**, not a marketed score ([AWS docs](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html)).

**Recommendation:** lead with **bands — Verified / Partially supported / Unsupported / No source** — driven by the per-claim verdicts (which are the genuinely defensible artifact), keep the numeric score as a secondary "detail" view, and *earn* the number later by calibrating on labeled outcomes (plot reliability diagrams from the eval harness). The per-claim SUPPORTED/PARTIAL/UNSUPPORTED table with source links is the thing a compliance officer can actually put in an audit file; the scalar is decoration.

### 1.6 Evaluation: proving the gate works

Datasets that exist and fit:

- **RAGTruth** — ~18K human-annotated RAG outputs with **word-level hallucination spans** across QA/data-to-text/summarization ([survey](https://arxiv.org/html/2505.04847)).
- **HaluBench** (Patronus) — 15K context/question/answer triples **including finance** (FinanceBench-derived) and medicine ([Patronus](https://www.patronus.ai/blog/lynx-state-of-the-art-open-source-hallucination-detection-model)).
- **LLM-AggreFact** — 11-dataset grounding benchmark; the standard leaderboard for verifier models ([llm-aggrefact.github.io](https://llm-aggrefact.github.io/blog)).
- **FACTS Grounding** (DeepMind) — grounded-generation leaderboard judged by a 3-frontier-LLM ensemble ([survey](https://arxiv.org/html/2505.04847)); **FaithBench**, **TofuEval**, **HalluLens** ([arxiv](https://arxiv.org/pdf/2504.17550)) round out the set. A Korean-finance multi-turn RAG benchmark (K-FinHallu) shows the field is moving into finance-specific eval ([arxiv](https://arxiv.org/pdf/2605.29523)).

**A credible CISO-facing harness for Emet** (none of this exists today):
1. Verifier-level: run Emet's verifier on RAGTruth + the HaluBench finance slice; report **precision/recall of the UNSUPPORTED flag** (not the Truth Score) vs. human labels.
2. System-level: a seeded internal corpus (the 9 docs, expanded) with ~200 questions including planted conflicts (the 90-day/30-day retention trick, scaled up) and unanswerables; report **hallucination catch rate, false-alarm rate, abstention correctness**.
3. Red-team file: adversarial prompts that try to smuggle unsupported claims past the gate.
4. Publish the harness results in the console — that's the artifact that maps to FINRA's "validation and human-in-the-loop review of model outputs" expectation (below).

---

## PART 2 — Competitive landscape, regulation, use cases, pricing

### 2.1 Do the deck's competitor claims still hold? Mostly, but the moat is thinner than the deck implies.

**Security/DLP incumbents — still don't score truth, but they have eaten the "stop shadow AI" job:**
- **Microsoft Purview**: DSPM for AI detects shadow AI; **prompt-level DLP reached GA in March 2026 for any M365 tenant with Copilot access (E1/E3 included)**, and browser DLP (Jan 2026) blocks sensitive data entry into ChatGPT/Gemini/DeepSeek in Edge ([Noraa Purview 2024–2026 guide](https://www.noraa.ca/blog/microsoft-purview-major-updates-2024-2026-implementation-guide); [Microsoft Learn](https://learn.microsoft.com/en-us/purview/ai-microsoft-purview)). No answer verification — but Emet's headline job ("stop unmanaged shadow-AI exposure") is now a checkbox inside the license the bank already owns. This directly weakens the deck's urgency framing.
- **Zscaler** AI Access Security: prompt visibility/classification, inline DLP on prompts and responses, MCP Gateway announced early 2026 ([Zscaler datasheet](https://www.zscaler.com/resources/data-sheets/zscaler-gen-ai-security-at-a-glance.pdf); [aurascape landscape](https://aurascape.ai/answers/ai-security-landscape-2026/)). **Netskope AI Guardrails shipped April 2026** — real-time prompt *and response* inspection with its 3,000-identifier DLP engine ([aurascape](https://aurascape.ai/answers/ai-security-landscape-2026/)). Still no factuality verification. Deck claim holds on truth-scoring; fails on "they only control access" — they now inspect responses inline.
- **CalypsoAI was acquired by F5 for $180M (closed Sept 2025)** and relaunched as **F5 AI Guardrails** — runtime inference security, adversarial protection, audit of AI interactions ([F5 press release](https://www.f5.com/company/news/press-releases/f5-to-acquire-calypsoai-to-bring-advanced-ai-guardrails-to-large-enterprises); [F5 blog](https://www.f5.com/company/blog/what-are-ai-guardrails)). The deck's competitor list is stale: CalypsoAI is now the AI-security arm of a $3B-revenue ADC vendor sold into every bank's network team. Still no per-answer factuality gate, though.
- **Lasso Security**: $28M raised, sub-50ms guardrails, shadow-AI discovery, agentic/MCP security ([appsecsanta](https://appsecsanta.com/lasso-security); [Pitchbook](https://pitchbook.com/profiles/company/539808-85)). Safety classification, not claim verification.

**Who has actually built per-answer verification (the deck says "no one at the point of use" — this is the weakest claim in the deck):**
- **AWS Bedrock Guardrails — contextual grounding check**: per-response grounding + relevance scores against retrieved sources, configurable threshold, "filters over 75% of hallucinated responses for RAG," priced **$0.10 per 1K text units** ([AWS docs](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html); [Bedrock Guardrails page](https://aws.amazon.com/bedrock/guardrails/)). Plus **Automated Reasoning checks** — formal-logic validation of responses against natural-language policies, "up to 99% accuracy" with provable explanations ([AWS docs](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-automated-reasoning-checks.html)). This is a hyperscaler shipping Emet's core mechanic as a $0.10/1K-units checkbox — for workloads already on Bedrock.
- **Vectara**: HHEM factual-consistency scoring per query, plus the **Hallucination Corrector "guardian agent"** (May 2025) that detects *and rewrites*, claiming sub-1% residual hallucination for <7B models ([PR Newswire](https://www.prnewswire.com/news-releases/vectara-announces-significant-step-toward-greater-reliability--accuracy-for-ai-agents-and-assistants-with-launch-of-vectara-hallucination-corrector-302453162.html); [VentureBeat](https://venturebeat.com/ai/beyond-detection-why-automatically-correcting-hallucinations-could-transform-enterprise-ai-adoption)). Vectara is a RAG platform, though — you must adopt their stack.
- **Cleanlab TLM**: per-answer 0–1 trustworthiness score over *any* LLM, claims 3x precision vs other real-time hallucination detectors for RAG, private deployment offered, enterprise pricing opaque ([Cleanlab TLM](https://help.cleanlab.ai/tlm/); [TLM for RAG](https://help.cleanlab.ai/tlm/use-cases/tlm_rag/)). **Architecturally, Cleanlab TLM is the closest thing to Emet's verification layer that exists as a product.**
- **Patronus AI** (Lynx + platform) and **Galileo** (Luna-2 small evaluator models; free agent-reliability tier launched 2025, Pro from $100/mo) sell hallucination detection as observability/eval for engineering teams ([Galileo free platform PR](https://www.prnewswire.com/news-releases/galileo-announces-free-agent-reliability-platform-302508172.html); [Respan Galileo-vs-Patronus](https://www.respan.ai/market-map/compare/galileo-ai-vs-patronus-ai)).
- **Glean** "verifies model outputs against source documents, generates line-by-line citations" inside its assistant ([Glean blog](https://www.glean.com/perspectives/top-ai-assistants-for-accurate-source-citations); [TechCrunch on Glean's layer strategy, Feb 2026](https://techcrunch.com/2026/02/15/the-enterprise-ai-land-grab-is-on-glean-is-building-the-layer-beneath-the-interface/)) — but only within Glean. **Writer** ships Knowledge-Graph RAG + configurable guardrails as a vertical stack ([SphereIQ RAG comparison](https://www.sphereinc.com/blogs/best-enterprise-rag-platforms-2026)).

**Honest assessment of the wedge.** The verification *mechanic* is commoditizing: AWS sells it for $0.10/1K text units, Vectara corrects rather than just flags, Cleanlab scores any model, Galileo gives detection away free. What nobody named above sells is Emet's specific *bundle*: **model-agnostic policy gateway + PII redaction + grounded RAG + per-claim verdicts + a compliance-legible audit trail, packaged for a CISO/CCO buyer rather than an ML engineer, in front of whatever assistant the bank already uses.** That bundle is real but it is a *packaging and distribution* moat, not a technology moat — and it is squeezed from above (Purview/Zscaler/Netskope own the gateway position and could bolt on a grounding API) and below (Bedrock/Vectara/Cleanlab own the verification position and could add governance UI). The most credible single threat: **Microsoft adding a Bedrock-style grounding check to Purview/Copilot** — same buyer, same console, zero procurement. Defensibility therefore depends on speed to a finance-specific evidence base (eval results, audit-mapping, regulator-ready reports) that a horizontal vendor won't build.

### 2.2 Regulatory tailwind — real, but be precise about which regs

- **EU AI Act**: GPAI obligations applied Aug 2, 2025 with Commission enforcement powers from **Aug 2, 2026**; Article 50 transparency also lands Aug 2, 2026. BUT the **Digital Omnibus provisional agreement (May 2026) pushed Annex III high-risk obligations to Dec 2, 2027** (Annex I embedded systems to Aug 2028) ([EU implementation timeline](https://artificialintelligenceact.eu/implementation-timeline/); [Legiscope deadlines](https://www.legiscope.com/blog/eu-ai-act-timeline-deadlines.html); [AI Act Service Desk](https://ai-act-service-desk.ec.europa.eu/en/ai-act/timeline/timeline-implementation-eu-ai-act)). Two consequences: (1) the "EU AI Act is coming" urgency slipped ~16 months; (2) an internal bank Q&A assistant is mostly *not* Annex III high-risk anyway (high-risk in finance = credit scoring, life/health insurance pricing). Don't over-lean on the AI Act in a US-financial-services pitch.
- **FINRA 2026 Annual Regulatory Oversight Report (Dec 2025)** is the strongest, most concrete hook. GenAI use implicates **Rule 3110 (Supervision), Rule 2210 (Communications), Rule 4511 (Books & Records)**, and FINRA explicitly expects: "storing prompt and output logs," "tracking which model version was used and when," "validation and human-in-the-loop review of model outputs, including regular checks for errors," and names **hallucinations as a key risk** ([FINRA GenAI section](https://www.finra.org/rules-guidance/guidance/reports/2026-finra-annual-regulatory-oversight-report/gen-ai); [Debevoise summary](https://www.debevoisedatablog.com/2025/12/11/finras-2026-regulatory-oversight-report-continued-focus-on-generative-ai-and-emerging-agent-based-risks/)). **Emet's audit trail + per-claim verification maps almost one-to-one onto this list — this is the "which control does this map to" answer for a broker-dealer CISO.**
- **Fed/OCC/FDIC model risk**: multiple sources report that in **April 2026 the agencies issued revised model-risk guidance (referred to as SR 26-2) replacing SR 11-7**, modernizing expectations for AI/LLMs ([glacis SR 11-7 guide](https://www.glacis.io/guide-sr-11-7); [arxiv SR 26-2-compatible framework](https://arxiv.org/pdf/2607.04103)). *I could not fetch the Fed's primary source in this pass — verify the SR number before quoting it to a bank.* Either way, MRM expectations for LLMs are converging on **continuous output monitoring as the primary control** because pre-deployment validation is insufficient for stochastic models ([the-algo SR 11-7/AI](https://www.the-algo.com/insights/ai-governance-financial-services-sr1107)) — which is precisely what a per-answer gate is.
- **NIST AI 600-1 (GenAI Profile)**: names **confabulation** as one of 12 GenAI risk categories and calls for measuring confabulation rates, setting error thresholds, and output-validation controls under MEASURE/MANAGE ([NIST AI 600-1 PDF](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf); [Modulos mapping](https://docs.modulos.ai/frameworks/nist-ai-rmf/generative-ai-profile)). Emet should ship a literal control-mapping table: per-claim verification → MEASURE 2.x confabulation testing; audit log → GOVERN/Books-and-Records; allow-listing → MAP.

### 2.3 Use cases, ranked (pain × willingness-to-pay × fit of claim-level verification)

1. **Legal research / contract review & deviation detection.** Strongest published evidence of pain anywhere: Stanford's peer-reviewed study found **Lexis+ AI hallucinated on >17% of queries and Westlaw AI-Assisted Research on ~33% — with RAG — against vendor claims of "hallucination-free"** ([Journal of Empirical Legal Studies 2025](https://onlinelibrary.wiley.com/doi/full/10.1111/jels.12413); [Stanford PDF](https://dho.stanford.edu/wp-content/uploads/Legal_RAG_Hallucinations.pdf)). Claim-level entailment against a defined corpus is a near-perfect fit (claims cite clauses/cases; support is checkable), the MVP already catches a retention-period conflict, and wrong answers carry malpractice-grade cost. This is the single most defensible use case — and it's inside the existing financial-services beachhead (in-house counsel, vendor contracts, policy deviation).
2. **Bank compliance / KYC-AML procedure lookup** (the current demo). FINRA/Treasury attention is explicit, compliance teams already ask about hallucinations, and RAG-with-citations is the accepted mitigation ([FinTech Global AML/AI 2026](https://fintech.global/2026/01/14/why-ai-is-becoming-essential-for-aml-in-2026/); [Moody's KYC GenAI](https://www.moodys.com/web/en/us/kyc/resources/insights/towards-interactive-smart-screening-with-generative-ai-in-kyc-workflows.html)). PwC's 2025 survey: 71% of compliance leaders expect net-positive AI impact — budget exists. Fit is excellent; buying urgency is exam-driven.
3. **Internal audit.** Same mechanics as #2; auditors must evidence every assertion, so per-claim SUPPORTED labels are the deliverable itself. Smaller budgets than compliance.
4. **Insurance claims/underwriting.** High cost-of-error and regulatory exposure, but verification against *policy documents* competes with structured decisioning tools, and underwriting AI falls under actual high-risk regimes (more sales friction). Good second vertical, not first.
5. **Healthcare/pharma (med-info, regulatory affairs).** Lynx showed the biggest small-verifier gains in medicine (+8.3% vs GPT-4o on PubMedQA) ([Patronus](https://www.patronus.ai/announcements/patronus-ai-launches-lynx-state-of-the-art-open-source-hallucination-detection-model)), but sales cycles and validation burdens are the longest. Later.

### 2.4 Pricing sanity check: "12% of base model spend, per seat"

This is the deck's most confused element and will draw fire:

- **Metering someone else's spend requires metering.** Emet has none today. You cannot invoice a percentage of a number you don't measure, and enterprises won't share provider bills; you'd have to proxy 100% of traffic (plausible for Emet's gateway, but only for traffic through Emet).
- **Percent-of-spend pricing is a known-contentious model.** In the closest analog (CloudZero at ~1–3% of cloud spend), the standard criticisms are: unjustifiable for smaller customers, awkward incentive (your bill grows when the input costs grow), and it pushes buyers to flat-priced rivals ([costpatrol on CloudZero pricing](https://costpatrol.io/blog/cloudzero-pricing); [Vendr CloudZero](https://www.vendr.com/marketplace/cloudzero)). Also note 12% of spend *punishes Emet* when token prices fall — and 70B token prices fell to $0.23–0.90/1M in 2026. At real token prices, a typical employee's actual model spend is nowhere near $60/seat/month unless on Copilot-style bundle pricing — the deck conflates "AI seat license" with "model token spend."
- **What comparables actually charge:** Bedrock Guardrails grounding = **usage: $0.10/1K text units** ([AWS](https://aws.amazon.com/bedrock/guardrails/)); Galileo = trace-volume tiers from $100/mo ([tooldirectory](https://tooldirectory.ai/tools/galileo)); LangSmith = **$39/seat/mo** ([xseek observability roundup](https://www.xseek.io/blogs/articles/best-ai-observability-platforms-in-2026-galileo-langsmith-more)); governance platforms (Credo, Holistic) = opaque enterprise contracts ([Openlayer on Credo pricing](https://www.openlayer.com/blog/post/credo-ai-reviews-pricing-alternatives)). The market norm for verification is **per-verification usage or flat per-seat**, not percent-of-spend.
- **Recommendation:** keep the ~$7–10/seat/month price point (it's plausibly right for a compliance add-on), but denominate it as a flat per-seat platform fee plus a metered verification allowance. Drop the "12% of model spend" framing entirely; it's harder to invoice, harder to forecast, and invites the CFO question "so if we negotiate cheaper tokens, you take a pay cut?"

---

## PART 3 — Prioritized improvement plan

### (a) Make the demo credible to a CISO — next 1–2 weeks

| # | Item | Why | Effort | Evidence |
|---|------|-----|--------|----------|
| 1 | **Move generation to Groq Developer tier; verifier to Llama-8B-instant on Groq or MiniCheck-Flan-T5-Large self-hosted** | Kills the 429 problem (1,000 RPM) and cuts generation to ~2–4s; cost ≈ dollars/week | Hours (OpenAI-compatible API) | §1.2 |
| 2 | **Stream the answer; run claim checks in parallel during streaming; attach verdicts ~1s after last token** | Turns 15s into ~3s perceived; converts the deck's indefensible "+250ms" into a defensible "zero added TTFT" story | 1–3 days | §1.3 |
| 3 | **Replace headline score with bands (Verified / Partial / Unsupported / No source); demote the 0–100 number to a details view with the per-claim table as the hero artifact** | The scalar invites the calibration attack (§1.5); the per-claim table is what maps to FINRA 3110/4511 evidence | 1 day | §1.5, §2.2 |
| 4 | **Basic auth on the tunnel + a persistent audit log (SQLite is fine this week) with export** | An unauthenticated public tunnel demo of a *security* product is self-refuting; the exported audit log is the CISO show-piece | 1 day | §2.2 |
| 5 | **One-slide control mapping: Emet feature → FINRA 3110/2210/4511, NIST AI 600-1 confabulation controls, MRM continuous-monitoring expectation** | Pre-answers "which control does this map to" | Half a day | §2.2 |

### (b) Make the product real — next 1–3 months

| # | Item | Why | Effort | Evidence |
|---|------|-----|--------|----------|
| 6 | **Eval harness + published numbers**: verifier P/R on RAGTruth + HaluBench-finance; system-level catch/false-alarm/abstention rates on a seeded corpus | The product *is* the gate; without measured gate quality there is nothing to sell, and small-verifier literature says the numbers will likely be good (~75–85% claim-level) | 1–2 weeks | §1.4, §1.6 |
| 7 | **Adopt a fine-tuned verifier properly** (license Bespoke-MiniCheck-7B or start with Flan-T5-Large; benchmark against the current 8B judge in the harness) | Generic 8B-as-judge is the weakest configuration; fine-tuned small checkers beat GPT-4o at ~1/100th the cost | 1 week + license conversation | §1.4 |
| 8 | **Implement the real "verification" signal** (cited source exists, span actually matches) and either build recency/cross-model consistency or delete them from the deck | The deck/code gap (6 signals claimed, 4 shipped, 1 silently substituted) is exactly the kind of thing technical diligence finds | 3–5 days for source-existence check | brief facts; §3 flags |
| 9 | **Spend/token metering + revised pricing (flat per-seat + verification usage)** | Can't invoice the current model at all; percent-of-spend framing is anti-precedent | 1 week for metering; pricing is a decision | §2.4 |
| 10 | **Postgres, SSO/OIDC, persistent governance state, real deployment (drop the quick-tunnel)** | Enterprise table stakes; blocks any pilot | 1–2 weeks | §2.1 buyer expectations |
| 11 | **Second demo vertical: contract/policy deviation review** | Strongest published pain evidence anywhere (17–33% hallucination in commercial legal RAG); mechanic already proven by the retention-conflict catch | 1 week (new corpus + prompts) | §2.3 |

### Deck items that will get torn apart in diligence — fix before showing it again

1. **"+250ms p50 added latency."** Not achievable for decompose-and-judge verification per every current source (LLM-judge = seconds; encoder checks = hundreds of ms *for whole answers on GPU*). Replace with "no added time-to-first-token; verification verdicts within ~1s of completion." (§1.3)
2. **"Nobody verifies at the point of use."** False as stated: AWS Bedrock contextual grounding ($0.10/1K units, >75% hallucination filtering), Vectara's Hallucination Corrector, Cleanlab TLM, Galileo Luna guardrails all verify per-answer in-line. The true claim is narrower: nobody packages model-agnostic verification *with governance and audit for a compliance buyer at the assistant layer*. Say that instead. (§2.1)
3. **Six trust signals in the deck, four in code, one substituted.** `retrieval_confidence` is not "verification," and an investor who asks to see the code will notice. Ship the real check or amend the deck — for a company whose brand is "we never paper over unsupported claims," this is an existential-irony risk.
4. **The Truth Score formula.** Unlearned weights, arbitrary caps, no calibration data. Defensible version: hard gate on per-claim verdicts (keep — it's a sound selective-prediction policy) + bands; the scalar only after calibration against the eval harness. (§1.5)
5. **"12% of base model spend."** Unmeterable today, anti-precedent, and shrinks as token prices fall. (§2.4)
6. **Shadow-AI urgency vs. Purview.** Prompt-level DLP went GA inside M365 licensing in March 2026; the pitch must lead with what Purview *cannot* do (verify answers, prove groundedness to an examiner), not with shadow-AI blocking, which the buyer already gets "free." (§2.1)
7. **Stale competitor slide.** CalypsoAI is now F5 AI Guardrails (acquired $180M, Sept 2025); Netskope shipped AI Guardrails (Apr 2026); Zscaler shipped an MCP gateway. (§2.1)
8. **EU AI Act urgency.** High-risk Annex III obligations slipped to Dec 2027 under the Digital Omnibus agreement, and internal Q&A assistants are mostly not high-risk. FINRA's Dec 2025 report is the stronger, nearer, more specific hook for the chosen beachhead. (§2.2)

### Unresolved / could not verify
- Exact LLM-AggreFact balanced-accuracy numbers for Bespoke-MiniCheck-7B vs GPT-4o (interactive leaderboard; couldn't extract — check https://llm-aggrefact.github.io directly).
- "SR 26-2" as the April 2026 replacement for SR 11-7 is reported by secondary sources ([glacis](https://www.glacis.io/guide-sr-11-7), [arxiv](https://arxiv.org/pdf/2607.04103)) but I did not reach the Federal Reserve primary source; confirm before citing to a bank.
- Cleanlab TLM and Patronus enterprise pricing (both opaque; contact-sales only).
- The "97% detection under 200ms" figure circulating in guardrail blogs is low-credibility; do not repeat.
