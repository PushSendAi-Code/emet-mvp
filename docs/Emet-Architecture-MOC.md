# Emet Architecture — Map of Content

The home note for Emet's architecture documentation (open this folder as an Obsidian vault).
This layer adds **identity, authorization, an organization hierarchy, and an admin dashboard**
on top of the original governance/verification core, **implemented and tested 2026-07-16**.

## Start here

- [[Demo-Script]] — **the 5–7 minute pitch walkthrough.** Every step is a real feature on the
  running app; start here if the goal is to show the MVP, not read the internals.
- [[Architecture-TO-BE]] — the system-wide picture: high-level architecture, component diagram,
  request flow, sequence diagram, project structure. Existing core in teal, this layer in amber.
- [[../ARCHITECTURE-AS-IS|ARCHITECTURE-AS-IS]] — what the pipeline was *before* this change
  (the untouched governance/verification/evidence core).

## Deep dives

- [[Authentication]] — login/logout, JWT, roles, the swappable-IdP seam. Code: `emet/auth/`.
- [[Authorization]] — the Policy Engine: models/tools/sources/limits/features resolved
  Org→Dept→Team→User, with parent-clamping. Code: `emet/authz/`.
- [[Organization-Hierarchy]] — the org/dept/team/user data model, multi-tenancy via `org_id`.
- [[Admin-Dashboard]] — the `/admin` console; all writes go through the Policy Engine.

## Decisions

- [[ADR-001-mvp-simple-auth]] — simple auth now, enterprise IdP later, one seam.
- [[ADR-002-hierarchical-policy]] — deterministic hierarchical policy, child-narrows-only.

## Layer at a glance

```mermaid
flowchart LR
  U["User / internal app"] -->|Bearer JWT| AUTH["Identity — emet/auth"]
  AUTH --> PE["Authorization — emet/authz<br/>Org→Dept→Team→User"]
  PE --> CORE["Governance · Verify · Evidence<br/>(existing core, unchanged)"]
  ADM["Admin dashboard /admin"] --> PE
  classDef new fill:#3b2e0e,stroke:#e8a33d,color:#f4e6c8,stroke-dasharray:5 3;
  classDef exist fill:#0e1420,stroke:#2dd4bf,color:#e8edf5;
  class AUTH,PE,ADM new;
  class CORE exist;
```

## Test evidence

End-to-end pass on the running app (`localhost:8000`), 2026-07-16:

| # | Check | Result |
|---|---|---|
| 1 | Gateway without token | **401** |
| 2 | Admin login + `/me` | role=admin, org=1 |
| 3 | Wrong password | **401** |
| 5 | User → admin endpoint | **403** |
| 7–9 | Org allows `{Gemini,70B}`, Team allows `{8B,Gemini}` → effective | **`{Gemini}`** (8B clamped) |
| 10 | User asks non-effective model | **Blocked** by authz, no model call, logged |
| 11 | User asks allowed model | **Verified**, real call, evidence stamped |
| 12 | Interaction tenancy | `org_id=1, user_id=2` |
| 13–14 | Admin creates org→dept→team→user; dup email | created; **400** |
| 15 | Daily request limit = 1 | **"Daily request limit reached (2/1)"** |
| 18 | Extension path without token | still works (optional auth) |

## Pending implementation (post-docs)

Aggregated from the deep dives — nothing below blocks the MVP:

- **Auth**: argon2id hashing · token denylist (true logout) · login rate-limiting / lockout ·
  password reset · the real `OIDCProvider`.
- **Authz**: wire `sources_allow` into `retrieval.search` · explicit `grant` deltas · per-request
  effective-policy cache · policy-change audit rows.
- **Org/Admin**: delete/deactivate endpoints · per-org (scoped) admin role · SCIM bulk import ·
  replace the reassignment `prompt()`s with a proper form.
- **Platform**: Alembic migrations (replace the boot-time `ALTER TABLE`) · scope the analytics
  dashboards per-tenant (audit is already org-scoped) · move `JWT_SECRET` to a managed secret.
