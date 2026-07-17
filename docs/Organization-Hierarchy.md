# Organization Hierarchy & Multi-Tenancy

> Part of the [[Emet-Architecture-MOC|Emet architecture]]. Status: **implemented**.
> Code: `emet/authz/models.py`, `emet/auth/models.py`. Related: [[Authorization]].

```
Organization
   └── Department
          └── Team
                 └── Users
```

Four tables model the hierarchy; policies attach at any level and resolve downward
([[Authorization]]). `org_id` is also the **tenant boundary** — it closes the
[[../ARCHITECTURE-AS-IS|AS-IS]] "single logical tenant" gap.

## Data model (as built)

```mermaid
erDiagram
  ORGANIZATION ||--o{ DEPARTMENT : has
  DEPARTMENT   ||--o{ TEAM : has
  ORGANIZATION ||--o{ USER : "employs"
  DEPARTMENT   ||--o{ USER : "(optional)"
  TEAM         ||--o{ USER : "(optional)"
  ORGANIZATION ||--o{ INTERACTION : "scopes (org_id)"
  USER         ||--o{ INTERACTION : "attributes (user_id)"
  POLICY }o--|| SCOPE : "binds via (scope_type, scope_id)"

  ORGANIZATION { int id PK  string name }
  DEPARTMENT   { int id PK  int org_id FK  string name }
  TEAM         { int id PK  int dept_id FK  string name }
  USER         { int id PK  string email  string password_hash  string role  int org_id FK  int dept_id FK  int team_id FK }
  POLICY       { int id PK  string scope_type  int scope_id  json models_allow  json tools_allow  json sources_allow  int daily_token_limit  int daily_request_limit  json features }
  INTERACTION  { int id PK  int org_id  int user_id  string band  "…existing evidence fields…" }
```

- A user always belongs to an **Organization**; `dept_id` and `team_id` are **nullable** — a
  user can sit directly under the org, or under a department with no team. Those columns are
  exactly what the resolver walks.
- `Department` is unique per `(org_id, name)`; `Team` per `(dept_id, name)`; `Policy` per
  `(scope_type, scope_id)` — at most one policy per scope.
- Foreign keys use `ON DELETE SET NULL` for user placement (deleting a team orphans its users to
  the parent, it does not delete people) and `CASCADE` for dept/team structure.

## Multi-tenancy: `org_id` on the evidence

`Interaction` gained nullable `org_id` and `user_id`. Every authorized request stamps them
(`pipeline.run` threads them into every `evidence.record`). The examiner view scopes to the
caller's org: a non-admin sees only their organization's interactions; an admin sees the whole
tenant (`evidence.query(..., org_id=...)`). Pre-auth rows carry `org_id=NULL` and are simply
un-scoped historical data.

> **Migration note:** `interactions` predates these columns, so `create_all()` alone would not
> add them. `emet/db.py` runs an idempotent `ALTER TABLE … ADD COLUMN IF NOT EXISTS` on boot,
> preserving existing evidence rather than dropping the table. A real deployment swaps this for
> Alembic — see pending work.

## Assigning people

Admins place and move users through the dashboard ([[Admin-Dashboard]]), which calls
`service.assign_user()`. The service uses a sentinel so "leave unchanged" and "clear to null"
are distinct operations (`PATCH /api/admin/users/{id}/assignment`). Roles are toggled via
`PATCH …/role`.

## Verified behaviour

Creating `Org → Dept → Team → User` end-to-end, placement into the hierarchy, and org-stamped
evidence (`org_id=1, user_id=2` for Sarah's interactions; a second tenant "Northwind Test Org"
created in-test) all pass — see [[Emet-Architecture-MOC#Test evidence]].

## Pending

Delete/deactivate endpoints (today creation + reassignment only) · cross-org admin scoping
(a per-org admin role vs. the current global admin) · bulk import (SCIM) when the enterprise IdP
lands.
