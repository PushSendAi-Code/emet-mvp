<!--
Hugging Face Spaces reads the YAML block below to configure the Space (Docker SDK,
port 7860). It is inert on GitHub. Deploy steps: DEPLOY.md.
-->
---
title: Emet
emoji: 🛡️
colorFrom: green
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# Emet — the trust layer between an organization and any AI assistant

Emet does not replace ChatGPT, Claude, Copilot, or Gemini. It sits **between** the
employee and whichever model the organization allows, and does four things on every
call: **governs** it, **protects the data** going in, **verifies** the answer coming
out, and **writes the evidence**.

Strategy and the research behind it: [`RESEARCH-SUMMARY.md`](RESEARCH-SUMMARY.md).
The thesis in one line:

> **Detection is becoming a commodity. Evidence that detection ran is not.**

## Run it

```bash
docker compose up -d                       # Postgres 17 + pgvector
./.venv/bin/pip install -r requirements.txt
./.venv/bin/python -m spacy download en_core_web_lg
./.venv/bin/uvicorn app:app --port 8000    # ingests the corpus on first boot

./.venv/bin/python demo.py                 # the CCO meeting, start to finish
./.venv/bin/python test_emet.py            # the load-bearing behaviours (19)
./.venv/bin/python eval_verifier.py        # measure the verifier
```

Needs `NVIDIA_API_KEY` and `GEMINI_API_KEY` in `.env`, plus Ollama running locally
(`nomic-embed-text` for embeddings, `qwen2.5:7b` as the self-hosted model).

## Adoption is one line

The gateway is OpenAI-compatible. An internal app changes its `base_url` and every
call it makes is now governed, redacted, verified, and on the record:

```python
client = OpenAI(base_url="http://emet.internal:8000/v1", api_key="...")
r = client.chat.completions.create(model="Gemini Flash Lite", messages=[...])
r.emet.band          # Verified | Partial | Unsupported | No source
r.emet.claims        # per-claim verdicts, with sources
r.emet.evidence_id   # the audit row
```

That one-line adoption cost **is** the distribution strategy. No endpoint agent, no
browser extension, no procurement.

## Architecture

```
employee / internal app
   │
   ├─ POLICY GATEWAY ........ emet/policy.py      refuse BEFORE any call is made
   ├─ PII ................... emet/redact.py      anonymize → call → re-hydrate
   ├─ ROUTER ................ emet/providers/     nvidia · gemini · ollama
   ├─ RETRIEVAL ............. emet/retrieval.py   corpus → pgvector
   ├─ VERIFY + GATE ......... emet/verify.py      claim-level, adversarial
   └─ EVIDENCE .............. emet/evidence.py    Postgres, append-only
```

## What is measured, and what is not

### The verifier — the only original IP, and now the only component with a number

`eval_verifier.py`, 53 labelled claims taken verbatim from `corpus/*.md`, 3 runs.

**Two suites, reported separately and never blended.** The easy suite is blatant
numeric contradiction ("180 days" against a policy that says 30). The hard suite is
what actually shows up in production: *plausible-absent* (true-sounding, simply not in
the corpus), *subtle-shift* (one word of scope changed), *overreach* (a real rule
stated too broadly), and *paraphrase* (true, but sharing no vocabulary with the source).

| verifier | hard precision | hard recall | **false-alarm rate** |
|---|---|---|---|
| Llama 3.1 8B | 80% | 80% | **33%** ← rejected |
| Llama 3.1 70B | 88% | 70% | 17% |
| Gemini Flash Lite | 100% | 60% | 0% |
| **GPT-OSS 120B** ← chosen | **87%** `[86–89]` | 70% `[60–80]` | **17%** |

**Precision is the number that decides the product**, not recall. A false positive means
telling a compliance officer that a true statement from their own policy is a
hallucination. Do that twice and the pilot is over. A *missed* lie is caught by the
human reviewer downstream — which is why the product is **"flags for human review,"
never "guarantees truth."** Published state of the art is 76% precision; GPT-5 with an
agentic framework managed 47.6%.

**The 8B was doing lexical matching, not entailment.** It flagged *"an outside vendor may
not keep our data longer than a month"* as unsupported — when the policy says exactly
that, in different words.

### Three things this eval is honest about

1. **A near-perfect score means the test is too easy.** The first version of this harness
   returned 100%/100%. That was a statement about the harness, not the verifier.
2. **The verifiers are not deterministic, even at temperature 0.** The same model scored
   100% precision on one run and 86% on the next. A single run compared two models on
   *noise*, and a config decision was nearly made on it. Always report the range.
3. **N = 16 hard cases is too few to separate two models.** Expand to 100+ and report a
   confidence interval before this goes near a customer or an investor.

### Everything else

- **Latency: ~2.5s** end to end (retrieval 0.15s; the rest is upstream). Measured across
  the catalogue on the same prompt: Llama 70B **56s**, GPT-OSS 120B 6.2s, Gemini Flash
  Lite **1.9s**, Llama 8B 1.3s. A 30x latency problem was a config change, not a
  re-architecture — which is what model-agnosticism is *for*.
- **Relevance floor: 0.60**, calibrated (`python -m emet.calibrate`), not guessed.
  Answerable questions bottom out at 0.662; out-of-corpus questions top out at 0.569.
  The old 0.32 would have let *"find me a real estate agent"* through at 0.52 — and
  answered it.
- **PII: Microsoft Presidio**, not regexes. It detects `PERSON`, which a regex cannot.
  Anonymize → call → re-hydrate: the model never sees a real identifier, the human still
  gets a useful answer, and only entity *types and counts* are logged — never values.
- **Attestation:** we record the model the **provider says it ran**. Live example: we
  request `gemini-flash-lite-latest`; Google runs `gemini-3.1-flash-lite`. Both values are
  stored and compared. That is what FINRA means by *"tracking which model version was used
  and when"* — and a log recording only the requested name would never have seen it.

## Three bugs the prototype taught us. Do not undo these.

1. **Claims are split in code, not by the model.** Letting the LLM decompose made the same
   answer become 11 claims one run and 1 the next; the score bounced 87/93/37.
2. **A missing verdict is not a fabrication.** Truncated verifier JSON once defaulted
   absent verdicts to UNSUPPORTED — so a good answer scored 37 and got BLOCKED, and it
   *looked exactly like the gate working*. A parse error impersonating a caught lie is the
   worst possible failure for this product. `NOT_ASSESSED` is its own verdict and never
   trips the gate.
3. **The gate is not an average.** One unsupported claim flags the answer and caps the
   score. A fabrication cannot be diluted by nine true sentences beside it.

## Honest scope

- **Four of six signals are real.** Recency and cross-model consistency are reported as
  `null`, not invented.
- **The 0–100 score is not calibrated** and is deliberately *not* the headline. It is a
  hand-weighted sum with hand-picked caps, fitted to no outcome data. Lead with the
  **band** and the **per-claim table** — those are what a human can act on and an auditor
  can file. The number earns its place only after calibration against outcomes.
- **Auth + authorization now shipped** (2026-07-16). JWT login with Admin/User roles, a
  deterministic Org→Dept→Team→User policy engine (models, tools, RAG sources, daily limits,
  features — child-narrows-only), `org_id` multi-tenancy on every interaction, and an admin
  console at `/admin`. Stdlib JWT + pbkdf2, no new deps; the `AuthProvider` seam swaps in
  Keycloak/WorkOS/Auth0 later. Design: [`docs/`](docs/Emet-Architecture-MOC.md). Seeded admin
  `admin@acme.com` / `admin` — **change it** and set `EMET_JWT_SECRET` before exposing this.
- **Per-scope access state now lives in Postgres** (the Policy Engine). The old in-memory
  `policy.STATE` remains only as the org-wide IT allow-list / last-line assertion.
- **The corpus is nine synthetic bank documents**, written for this MVP — not real bank
  policy. They interlock deliberately: the Northwind DPA's 90-day retention contradicts
  the Master Template's 30-day standard, so contract questions have a real deviation to
  find.
- `_prototype/` is the original proof of concept, kept for reference. Nothing imports it.

## The thing code cannot answer

Zero customer conversations have happened. Every load-bearing assumption in
`RESEARCH-SUMMARY.md` — above all, *that anyone will pay for a measured confabulation
rate* — is unverified, and the research explicitly **found no buyer saying it out loud**.

That is the critical path. Not this repo.
