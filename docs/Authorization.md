# Authorization & the Policy Engine

> Part of the [[Emet-Architecture-MOC|Emet architecture]]. Status: **implemented**.
> Code: `emet/authz/`. Decision: [[ADR-002-hierarchical-policy]].

The deterministic access-control front gate. This is the Postgres home the README promised for
`policy.STATE` — *"governance state is in-memory; it moves to Postgres the moment a second admin
touches it."* It runs on every request and decides which **models**, **tools**, and **RAG
sources** a principal may use, plus **daily limits** and **feature permissions**, resolved along
**Organization → Department → Team → User**.

> Not the LLM governor. `emet/governor.py` classifies a prompt by *meaning* on the web path.
> This engine is deterministic and policy-driven — no model call. They are complementary.

## What a policy grants

A `Policy` row (`emet/authz/models.py`) binds to any scope via `(scope_type, scope_id)`:

| Field | Meaning | Null =|
|---|---|---|
| `models_allow` | assistants the scope may use | inherit parent's set |
| `tools_allow` | governed tools (`web:ChatGPT`, `web:Claude`, `retrieval`) | inherit |
| `sources_allow` | approved corpus docs available to RAG | inherit |
| `daily_token_limit` | tokens/day cap | inherit |
| `daily_request_limit` | requests/day cap | inherit |
| `features` | `{name: bool}` over the feature catalogue | feature stays on |

The grantable universe lives in `emet/authz/catalogue.py` (`ALL_MODELS`, `ALL_TOOLS`,
`ALL_SOURCES`, `ALL_FEATURES`) so "what can be granted" and "what is granted" never drift.

## Resolution — the one invariant

`emet/authz/resolver.py` folds each scope's policy in, top-down. The invariant that makes it
safe to expose four editable levels to admins:

> **A child can only ever NARROW what its parent granted. Never widen.**

- **Allow-lists** (models/tools/sources): each level that sets a list **intersects** it with the
  running set. A team cannot grant a model the org withheld.
- **Numeric limits**: the **tightest (minimum)** value along the chain wins. A team cannot raise
  a cap the org set.
- **Features**: enabled only if **no** level in the chain disables it (AND semantics).

"Lower-level override where appropriate" therefore means *tighten* — the only override direction
that cannot privilege-escalate. To widen, an admin edits the parent.

```mermaid
flowchart TD
  D["EffectivePolicy = full catalogue (defaults)"] --> O["apply Org policy<br/>models ∩=, limits min=, features AND"]
  O --> DE["apply Dept policy"]
  DE --> TE["apply Team policy"]
  TE --> U["apply User policy"]
  U --> R["Effective: models · tools · sources · limits · features · resolved_from[]"]
```

**Worked example (from the test suite):** Org allows `{Gemini, Llama-70B}`; Team allows
`{Llama-8B, Gemini}`. Effective for a user in that team = `{Gemini}` — the 8B was clamped away
because the org never granted it, and 70B fell out because the team narrowed past it.

The resolver is pure and deterministic: same inputs, same output, no side effects.

## The gate — `authorize()` (`emet/authz/engine.py`)

```mermaid
flowchart TD
  A["authorize(principal, model?, tool?, feature?, est_tokens)"] --> E["resolve_effective_policy()"]
  E --> F{"feature in eff.features?"}
  F -- no --> X["DENY: feature not permitted"]
  F -- yes --> M{"model in eff.models?"}
  M -- no --> X2["DENY: model not permitted"]
  M -- yes --> T{"tool in eff.tools?"}
  T -- no --> X3["DENY: tool not permitted"]
  T -- yes --> L{"usage_today under daily limits?"}
  L -- no --> X4["DENY: daily limit reached"]
  L -- yes --> OK["ALLOW + effective policy"]
```

`usage_today(email)` counts requests and sums tokens from the evidence log since 00:00 UTC — the
audit trail doubles as the usage meter, so there is no second source of truth to drift.

Every **DENY is written to the evidence log** by the caller (gateway/console), stamped with the
principal's org, exactly like an IT allow-list refusal. *A refusal that isn't logged is not a
control.* Verified: a policy-blocked request lands as a `Blocked` interaction row.

## Where it sits in the request path

The engine runs at the API boundary, before the pipeline. The original `policy.check()`
allow-list is retained as a **last-line assertion** — defence in depth, minimal blast radius.
See the request-flow and sequence diagrams in [[Architecture-TO-BE]] §3–4.

## Pending

Explicit `grant` deltas (to widen within a parent's superset without editing the parent) ·
source-level filtering of retrieval hits by `sources_allow` (today `sources_allow` is resolved
and exposed; wiring it into `retrieval.search` is the next step) · caching the effective policy
per request to avoid re-resolution on the hot path · policy-change audit rows.
