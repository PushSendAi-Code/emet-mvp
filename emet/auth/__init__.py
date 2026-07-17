"""Identity plane.

Deliberately thin and deliberately swappable. Everything downstream of a login
depends only on a `Principal` (emet/auth/provider.py) — never on *how* that
principal was authenticated. Replacing LocalPasswordProvider with an enterprise
IdP (Keycloak/WorkOS/Auth0) changes this package and nothing else. See ADR-001.
"""
from .provider import AuthProvider, LocalPasswordProvider, Principal, get_provider

__all__ = ["AuthProvider", "LocalPasswordProvider", "Principal", "get_provider"]
