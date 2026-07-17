# ADR-001 — Simple auth now, swappable to an enterprise IdP later

> Status: **accepted & implemented** (2026-07-16). See [[Authentication]].

## Context

The MVP had no authentication — the README calls an open security product "a self-refuting
artifact." We need login/logout, user accounts, password auth, tokens, and Admin/User roles now,
without committing to Keycloak/WorkOS/Auth0 (procurement, hosting, and integration cost we cannot
justify pre-revenue), and without painting ourselves into a corner when an enterprise buyer
demands SSO.

## Decision

Ship **local email+password auth with stdlib JWT**, isolated behind a single `AuthProvider`
interface and a provider-agnostic `Principal`.

- **JWT (HS256) and password hashing (pbkdf2_sha256) on the standard library.** No PyJWT, no
  passlib, no argon2 build step. Zero new dependencies; the entire security surface is a few
  readable files.
- **The swap seam is the `Principal`.** Nothing outside `emet/auth/` imports a provider, token,
  or password. Authorization, the pipeline, and the routes consume a `Principal` and only a
  `Principal`. Replacing `LocalPasswordProvider` with an `OIDCProvider` is a config flip plus one
  class; `Principal.from_claims()` (the per-request hot path) is unchanged.
- **Roles are coarse** (`admin`/`user`) — enough to gate the admin surfaces. Fine-grained
  capability is the Policy Engine's job ([[ADR-002-hierarchical-policy]]), not a role column.

## Consequences

- ✅ Real, salted, iterated password hashing and signed, expiring, type-checked tokens today.
- ✅ The migration to an enterprise IdP is contained to one module and pre-planned.
- ⚠️ pbkdf2 is not argon2; the dev JWT secret is a placeholder. Both are flagged loudly and are
  environment-overridable. Production must set `EMET_JWT_SECRET` and should move to argon2id.
- ⚠️ Stateless JWT means logout is client-side until a denylist is added.
- ⚠️ One pragmatic exception: `/api/verify-external` (the browser extension) uses *optional* auth
  so the existing demo keeps working. Documented, not permanent.

## Alternatives rejected

- **Server-side sessions** — simpler logout, but a stateful store the OpenAI-compatible gateway
  (used by headless internal apps) does not want. JWT travels as a Bearer header cleanly.
- **Adopt an IdP immediately** — real cost and integration risk for an unvalidated product; the
  interface lets us defer it without lock-in.
