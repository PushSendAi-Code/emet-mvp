"""FastAPI dependencies: turn a Bearer token into a Principal, and gate by role.

    current_user      -> 401 if not a valid access token
    require_role(r)    -> 403 if the Principal lacks role r
    optional_user      -> a Principal or None (extension/demo paths that predate auth)

These are the only things the routes import. The token machinery and the provider
stay hidden behind them.
"""
from fastapi import Depends, Header, HTTPException

from . import tokens
from .provider import Principal


def _principal_from_header(authorization: str | None) -> Principal | None:
    if not authorization or not authorization.lower().startswith("bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    try:
        claims = tokens.verify(token, expect="access")
    except tokens.TokenError:
        return None
    return Principal.from_claims(claims)


def current_user(authorization: str | None = Header(default=None)) -> Principal:
    p = _principal_from_header(authorization)
    if p is None:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return p


def optional_user(authorization: str | None = Header(default=None)) -> Principal | None:
    """For the browser-extension paths that must keep working during the MVP.

    Auth is *offered* but not *required* here — a missing token yields None and the
    route falls back to a system principal. Documented as MVP pragmatism in
    docs/Authentication.md, not a permanent exemption.
    """
    return _principal_from_header(authorization)


def require_role(role: str):
    def _dep(user: Principal = Depends(current_user)) -> Principal:
        if user.role != role and not user.is_admin:
            raise HTTPException(status_code=403,
                                detail=f"Requires role: {role}")
        return user
    return _dep
