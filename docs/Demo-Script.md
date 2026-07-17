# Emet — MVP Demo Script (pitch walkthrough)

> A 5–7 minute live flow for a pitch. Every step is a real feature on `localhost:8000`,
> not a mockup. Logins: **admin** `admin@acme.com` / `admin` · **user** `sarah@acme.com` /
> `sarah`. Part of the [[Emet-Architecture-MOC|architecture docs]].

**The one line:** *Detection is becoming a commodity. Evidence that detection ran is not.*
Emet sits between your people and any AI assistant and does four things on every call —
**governs** it, **protects the data**, **verifies** the answer against your own documents, and
**writes the evidence**.

---

## 0. Sign in (10s)
Open `localhost:8000` → the login gate. Sign in as **admin**. Point out the tagline: *"AI
compliance & trust layer between your people and any AI assistant."* This is a governed product
— it opens locked, not on an open URL.

## 1. "What is our AI doing?" — the Dashboard (45s)
Land on the **AI compliance dashboard**. 61 interactions, 28 refused *at the gateway before any
data left the building*, 19 PII entities stopped, 100% coverage, per-model mix, verdict mix.

> **Say:** "Most companies cannot answer 'what is our AI doing?' at all. This is that answer, on
> the record."

## 2. A governed answer you can trust — Ask (60s)
Go to **Ask** (it defaults to a working model). Ask: *"What KYC documents are required for a
commercial loan over $500K?"* → **Verified**, with:
- a real answer **cited to your own SOP** ([S1][S2]…),
- **claim-by-claim SUPPORTED verdicts** — the auditable artifact no access-control tool
  produces,
- **attestation**: requested `gemini-flash-lite-latest`, provider ran `gemini-3.1-flash-lite`
  (⚠ version drift) — *exactly what FINRA means by "which model version was used and when."*

> **Say:** "Emet didn't write this. Your approved model did. Emet verified every sentence against
> your documents."

## 3. Data never leaves — PII redaction (45s)
Ask the sample with an identity in it: *"…for John Smith, SSN 452-11-8374?"* → the answer still
lands, but **PII stopped** shows `PERSON`/`US_SSN` were stripped *before* the model was called.
The model never saw a real identifier; the human still got a useful answer.

## 4. The gateway refuses — blocked assistant (30s)
Ask: *"Can I use Grok for customer data?"* — or open the **Policy** tab. Grok is **blocked**,
and not arbitrarily: *IT Security Standard 3.1.3 in the corpus prohibits it by name.* The refusal
happens in-process, before any request is built, and it's written to the log.

> **Say:** "A block that isn't logged is a feature. A block that is logged is a control."

## 5. It won't invent — out of scope (20s)
Ask: *"Find me a real estate agent near the Google office."* → **No source.** Emet declines
rather than answer from ungoverned knowledge. Honesty over confident invention.

## 6. It catches an ungoverned tool — ChatGPT (web) (60s)
On **Chat**, pick **ChatGPT (web)** and ask the KYC question. The **LLM governor** classifies it
(`Confidential · customer_data`) and redacts before sending; Emet drives your ChatGPT session,
then **verifies the result → Unsupported**, because ChatGPT's generic answer isn't grounded in
your SOP. Runs reliably against a signed-in session (verified live, incl. on an enterprise
laptop) — demo it with confidence.

> **Say:** "Even when the answer comes from a tool we don't control — the employee's own ChatGPT
> — we still govern the prompt and catch when the answer isn't backed by your policy."
>
> *(Internal note, not for the room: the residual engineering caveat here is maintenance, not
> reliability — it automates the consumer web app, so it's one session per user and DOM selectors
> need upkeep across ChatGPT UI changes. The browser extension in `extension/` is the path that
> scales.)*

## 7. The examiner view — Evidence (40s)
Open **Evidence**. Filter to "touched customer data." Click a row → the full record: question
(post-redaction), answer, per-claim verdicts, sources, model attestation, latency. Hit **Export
CSV** — a record you can hand an auditor.

> **Say:** "'Show me every AI interaction that touched customer data, what was redacted, what was
> blocked, which answers weren't supported.' That question is the sale. This is the answer."

## 8. The number nobody else has — Measure (30s)
Open **Measure**: the **confabulation rate**, per model, against a threshold — *the exact
artifact NIST AI 600-1 asks for.* No access-control competitor can produce it, because none of
them check whether the answer was true.

## 9. Enterprise-ready control — Admin (60s)
Go to **/admin**. Show **Users** across Org → Dept → Team, **Organization** hierarchy, and
**Policies**: grant models/tools/RAG-sources/limits at any level, resolved Org→Dept→Team→User
with **child-narrows-only** safety. Everything flows through the Policy Engine — configure and
enforce are the same object.

> **Say:** "Simple auth today, but the identity layer is built to swap in Keycloak / WorkOS /
> Auth0 without touching the rest — MVP now, enterprise-ready by design."

---

## Close
Four things on every call — govern, protect, verify, record — across API models *and* the tools
your people already use, with the audit trail as the product. **The honest caveat:** zero
customer conversations have happened yet; whether buyers will pay for a measured confabulation
rate is the critical path — not the code.

## Reset for a clean demo
Seeded state is `admin@acme.com`/`admin` + `sarah@acme.com`/`sarah`, org **Acme Bank → Retail
Banking → Lending Ops**. To restore a pristine DB: `docker compose down -v && docker compose up
-d`, then restart the app (it re-ingests the corpus and re-seeds identity on first boot).
