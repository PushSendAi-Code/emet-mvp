"""The swap seam.

`AuthProvider` is the ONE interface the rest of the system knows about. Today the
only implementation reads a password hash out of Postgres. Tomorrow an
`OIDCProvider` validates a token from Keycloak/WorkOS/Auth0 and maps its claims to
the same `Principal`. Nothing in emet/authz, emet/pipeline, or the routes changes,
because none of them import a provider — they import a Principal. See ADR-001.
"""
from abc import ABC, abstractmethod
from dataclasses import dataclass

from sqlalchemy import select

from ..config import AUTH_PROVIDER
from ..db import session
from .models import User
from .passwords import verify_password


@dataclass
class Principal:
    """The authenticated caller. Provider-agnostic by construction.

    Everything downstream — authorization, evidence stamping, admin gating —
    consumes this and only this. It is the contract that makes the IdP swappable.
    """
    user_id: int
    email: str
    role: str                    # "admin" | "user"
    org_id: int | None = None
    dept_id: int | None = None
    team_id: int | None = None
    display_name: str = ""

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @classmethod
    def from_claims(cls, c: dict) -> "Principal":
        """Rebuild a Principal from verified JWT claims (no DB hit on hot path)."""
        return cls(
            user_id=int(c["sub"]), email=c["email"], role=c.get("role", "user"),
            org_id=c.get("org"), dept_id=c.get("dept"), team_id=c.get("team"),
            display_name=c.get("name", ""),
        )


class AuthProvider(ABC):
    @abstractmethod
    def authenticate(self, email: str, password: str) -> Principal | None:
        """Return a Principal on success, None on failure. Never raise on bad creds."""


class LocalPasswordProvider(AuthProvider):
    """MVP default: email + password hash in Postgres."""

    def authenticate(self, email: str, password: str) -> Principal | None:
        with session() as s:
            user = s.execute(
                select(User).where(User.email == email.lower().strip())
            ).scalar_one_or_none()
        if not user or not user.is_active:
            return None
        if not verify_password(password, user.password_hash):
            return None
        return Principal(
            user_id=user.id, email=user.email, role=user.role,
            org_id=user.org_id, dept_id=user.dept_id, team_id=user.team_id,
            display_name=user.display_name,
        )


_PROVIDERS = {"local": LocalPasswordProvider}


def get_provider() -> AuthProvider:
    """Resolve the configured provider. The single place a future IdP is wired in."""
    try:
        return _PROVIDERS[AUTH_PROVIDER]()
    except KeyError:
        raise RuntimeError(
            f"unknown EMET_AUTH_PROVIDER={AUTH_PROVIDER!r}; "
            f"known: {sorted(_PROVIDERS)}") from None
