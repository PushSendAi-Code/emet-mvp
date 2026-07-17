# Authentication

> Part of the [[Emet-Architecture-MOC|Emet architecture]]. Status: **implemented**.
> Code: `emet/auth/`. Decision: [[ADR-001-mvp-simple-auth]].

Simple, self-contained, and deliberately swappable. The MVP authenticates with email +
password and issues a stdlib JWT — no Keycloak, WorkOS, or Auth0 — but the whole module sits
behind one interface so an enterprise IdP drops in later without touching authorization, the
pipeline, or the routes.

## The one rule that makes the IdP swappable

Everything downstream of login depends on a **`Principal`** and nothing else:

```python
@dataclass
class Principal:
    user_id: int
    email: str
    role: str                 # "admin" | "user"
    org_id / dept_id / team_id: int | None
    display_name: str
```

No module outside `emet/auth/` imports a provider, a password, or a token — they import a
Principal. That is the seam. `emet/auth/provider.py`:

```mermaid
flowchart LR
  L["/api/auth/login"] --> P{{"AuthProvider (interface)"}}
  P -.today.-> LP["LocalPasswordProvider<br/>email + pbkdf2 hash in Postgres"]
  P -.later.-> OI["OIDCProvider<br/>Keycloak / WorkOS / Auth0<br/>(maps IdP claims → Principal)"]
  LP --> PR["Principal"]
  OI --> PR
  PR --> T["tokens.issue_pair()<br/>access + refresh JWT"]
  classDef new fill:#3b2e0e,stroke:#e8a33d,color:#f4e6c8,stroke-dasharray:5 3;
  class OI new;
```

Swapping the provider is a `config.AUTH_PROVIDER` change plus one new class implementing
`authenticate(email, password) -> Principal | None`. The `Principal.from_claims()` path (used
on every request) stays identical, so an OIDC access token and a local one are indistinguishable
to the rest of the system.

## Endpoints (`emet/auth/routes.py`)

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/auth/login` | email+password → `{access_token, refresh_token, user}` |
| POST | `/api/auth/refresh` | refresh token → new access/refresh pair |
| POST | `/api/auth/logout` | client discards token (stateless; hook for future denylist) |
| GET | `/api/auth/me` | the current Principal (used by the UI to gate the Admin link) |

## Token & password machinery

- **JWT (`tokens.py`)** — HS256, hand-rolled on `hmac`/`hashlib`, so there is no PyJWT
  dependency and the ~40-line security surface is fully visible. Access tokens are short-lived
  (`ACCESS_TTL_MIN`, default 60 min); refresh tokens last 7 days. `verify()` checks signature
  (constant-time), expiry, and token *type* — a refresh token cannot be replayed as an access
  token.
- **Passwords (`passwords.py`)** — `pbkdf2_sha256`, 200k iterations, per-password salt,
  constant-time compare. The stored format `pbkdf2_sha256$iters$salt$hash` carries its own
  parameters, so raising the work factor or moving to argon2 later does not invalidate existing
  hashes. Production should swap in argon2id; this is a real KDF, not a placeholder.

## Enforcement (`emet/auth/deps.py`)

Three FastAPI dependencies are the only things the routes touch:

- `current_user` → 401 unless a valid **access** Bearer token is present.
- `require_role("admin")` → 403 unless the Principal is an admin. Guards all `/api/admin/*`.
- `optional_user` → a Principal *or* `None`, for the browser-extension path
  (`/api/verify-external`) that predates the login flow. Auth is offered, not required, there;
  a token attributes the interaction to an org, its absence records it unattributed. This is
  MVP pragmatism to avoid bricking the extension demo — not a permanent exemption.

The console (`static/index.html`) wraps `window.fetch` so a stored token is attached to every
`/api` and `/v1` call automatically, and a 401 re-shows the login gate. The rest of the console
code stays auth-unaware.

## Bootstrap

`emet/seed.py` runs once on first boot (only if the users table is empty — it never clobbers
real accounts): it creates `Acme Bank → Retail Banking → Lending Ops`, an admin
(`EMET_ADMIN_EMAIL`/`EMET_ADMIN_PASSWORD`, default `admin@acme.com`/`admin`), and the demo user
`sarah@acme.com` placed in that team. Change these in any real deployment.

## Verified behaviour

Login (admin + user), wrong-password → 401, unauthenticated gateway call → 401, user hitting an
admin route → 403, and `/me` role resolution all pass the end-to-end test in
[[Emet-Architecture-MOC#Test evidence]].

## Pending (see [[Architecture-TO-BE]] §pending)

Argon2id hashing · token denylist for true server-side logout · account lockout / rate-limiting
on login · password-reset flow · the real `OIDCProvider`.
