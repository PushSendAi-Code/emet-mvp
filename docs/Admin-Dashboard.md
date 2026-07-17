# Admin Dashboard

> Part of the [[Emet-Architecture-MOC|Emet architecture]]. Status: **implemented**.
> Code: `static/admin.html`, `emet/authz/routes.py`, `emet/authz/service.py`.

A separate console at **`/admin`** for administrators to manage identity, hierarchy, and policy.
Its design rule mirrors the one from the evidence layer:

> The dashboard modifies policy **through the Policy Engine's service layer**, never by
> bypassing it. "Configure a policy" and "enforce a policy" are the same `Policy` row observed
> at two times.

## Architecture

```mermaid
flowchart LR
  UI["static/admin.html<br/>Analytics · Users · Org · Policies · Audit"]
  UI -- "Bearer (admin) JWT" --> R["/api/admin/* — require_role('admin')"]
  R --> SVC["service.py<br/>the ONLY writer of org/user/policy"]
  SVC --> DB[("organizations · departments · teams<br/>users · policies")]
  R -- "read views" --> EV["evidence.py (existing)<br/>audit · overview · confabulation"]
  DB -. "read on next request" .-> PE["Policy Engine (resolver)"]
  classDef new fill:#3b2e0e,stroke:#e8a33d,color:#f4e6c8,stroke-dasharray:5 3;
  class UI,R,SVC new;
```

Every `/api/admin/*` route carries `dependencies=[Depends(require_role("admin"))]`, so the page
is public HTML but useless without an admin token — a non-admin who opens `/admin` gets a "role
required" message client-side and 403s server-side. Defence at the boundary, not just the UI.

## What an admin can do (mapped to the request)

| Dashboard action | Endpoint | Writer |
|---|---|---|
| View trust/risk analytics | `GET /api/admin/analytics` | reuses `evidence.overview` + `confabulation_rate` |
| View audit log (whole tenant) | `GET /api/admin/audit` | reuses `evidence.query` |
| List / create users | `GET·POST /api/admin/users` | `service.create_user` |
| Assign user to dept/team | `PATCH /api/admin/users/{id}/assignment` | `service.assign_user` |
| Manage user role | `PATCH /api/admin/users/{id}/role` | `service.set_role` |
| Create org / dept / team | `POST /api/admin/{organizations,departments,teams}` | `service.create_*` |
| Configure a policy (any scope) | `PUT /api/admin/policies/{scope_type}/{scope_id}` | `service.upsert_policy` |
| Configure model / MCP-tool / RAG-source access | same PUT (allow-lists) | `service.upsert_policy` |
| Inspect a user's effective policy | `GET /api/admin/effective-policy/{user_id}` | `resolver` + `usage_today` |
| See grantable options | `GET /api/admin/catalogue` | `catalogue.py` |

## The five tabs

- **Analytics** — org-wide totals, PII stopped, confabulation rate (overall + per model), version
  drift. Straight from the evidence log.
- **Users** — table with role badges and hierarchy placement; create-user form; per-row *make
  admin/user*, *reassign*, and *effective* (shows the resolved policy + today's usage — the
  "why" behind a grant, for debugging inheritance).
- **Organization** — create org/dept/team; live tree view with ids.
- **Policies** — pick a scope (org/dept/team/user) + target, load its policy, then check the
  allowed models/tools/sources, set daily limits, toggle features, and save. Unchecked allow-lists
  mean *inherit*; the form says so.
- **Audit log** — the tenant-wide examiner table, now showing `org_id`.

## The "through the engine" guarantee

`service.py` is the single writer of org/user/policy state; the resolver reads those rows on the
next request. There is no path where the dashboard sets access that the engine doesn't enforce,
and no in-memory admin state to fall out of sync — the very drift the README flagged about
`policy.STATE`.

## Verified behaviour

Admin CRUD (org→dept→team→user), duplicate-email → 400, role toggle, policy save + immediate
enforcement, and effective-policy resolution all pass — see [[Emet-Architecture-MOC#Test evidence]].

## Pending

Delete/deactivate controls · policy-change audit trail (who changed what, when) · inline confirm
dialogs replacing the two `prompt()` reassignment fields · per-org admin scoping.
