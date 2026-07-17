"""/api/auth/* — login, refresh, logout, me.

Stateless JWT, so "logout" is client-side by design (drop the token). The endpoint
exists for a clean API and for the day a token denylist is added; it is honest
about being a no-op server-side today.
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from . import tokens
from .deps import current_user
from .provider import Principal, get_provider

router = APIRouter(prefix="/api/auth", tags=["auth"])


class LoginBody(BaseModel):
    email: str
    password: str


@router.post("/login")
def login(body: LoginBody):
    principal = get_provider().authenticate(body.email, body.password)
    if principal is None:
        # Same message for unknown-user and wrong-password: never reveal which.
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return {**tokens.issue_pair(principal), "user": _me(principal)}


class RefreshBody(BaseModel):
    refresh_token: str


@router.post("/refresh")
def refresh(body: RefreshBody):
    try:
        claims = tokens.verify(body.refresh_token, expect="refresh")
    except tokens.TokenError as e:
        raise HTTPException(status_code=401, detail=str(e)) from None
    principal = Principal.from_claims(claims)
    return tokens.issue_pair(principal)


@router.post("/logout")
def logout():
    # Stateless: the client discards the token. Kept for API symmetry and as the
    # hook point for a future denylist.
    return {"ok": True, "detail": "Discard the token client-side."}


@router.get("/me")
def me(user: Principal = Depends(current_user)):
    return _me(user)


def _me(p: Principal) -> dict:
    return {"user_id": p.user_id, "email": p.email, "role": p.role,
            "org_id": p.org_id, "dept_id": p.dept_id, "team_id": p.team_id,
            "display_name": p.display_name, "is_admin": p.is_admin}
