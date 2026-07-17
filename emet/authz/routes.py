"""/api/admin/* — the admin dashboard's backend. Admin-only, every route.

All state changes go through emet/authz/service.py, which is the only writer of
org/user/policy rows. Read views (audit, analytics) reuse the existing evidence
layer so there is one source of truth for "what happened".
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from .. import evidence
from ..auth.deps import require_role
from ..auth.provider import Principal
from . import service
from .engine import usage_today
from .resolver import resolve_effective_policy

router = APIRouter(prefix="/api/admin", tags=["admin"],
                   dependencies=[Depends(require_role("admin"))])


# --- catalogue + hierarchy -------------------------------------------------

@router.get("/catalogue")
def catalogue():
    return service.capability_catalogue()


@router.get("/org-tree")
def org_tree():
    return {"organizations": service.org_tree()}


class OrgBody(BaseModel):
    name: str


@router.post("/organizations")
def create_org(body: OrgBody):
    return service.create_org(body.name)


class DeptBody(BaseModel):
    org_id: int
    name: str


@router.post("/departments")
def create_dept(body: DeptBody):
    return service.create_department(body.org_id, body.name)


class TeamBody(BaseModel):
    dept_id: int
    name: str


@router.post("/teams")
def create_team(body: TeamBody):
    return service.create_team(body.dept_id, body.name)


# --- users -----------------------------------------------------------------

@router.get("/users")
def list_users():
    return {"users": service.list_users()}


class NewUserBody(BaseModel):
    email: str
    password: str
    role: str = "user"
    display_name: str = ""
    org_id: int | None = None
    dept_id: int | None = None
    team_id: int | None = None


@router.post("/users")
def create_user(body: NewUserBody):
    try:
        return service.create_user(**body.model_dump())
    except Exception as e:  # unique-violation etc. -> 400, not 500
        raise HTTPException(status_code=400, detail=str(e)) from None


class AssignBody(BaseModel):
    # Absent field = leave unchanged; explicit null = clear the assignment.
    org_id: int | None = None
    dept_id: int | None = None
    team_id: int | None = None


@router.patch("/users/{user_id}/assignment")
def assign_user(user_id: int, body: AssignBody):
    fields = body.model_dump(exclude_unset=True)
    try:
        return service.assign_user(
            user_id,
            org_id=fields.get("org_id", ...),
            dept_id=fields.get("dept_id", ...),
            team_id=fields.get("team_id", ...))
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from None


class RoleBody(BaseModel):
    role: str


@router.patch("/users/{user_id}/role")
def set_role(user_id: int, body: RoleBody):
    try:
        return service.set_role(user_id, body.role)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None


# --- policies --------------------------------------------------------------

@router.get("/policies/{scope_type}/{scope_id}")
def get_policy(scope_type: str, scope_id: int):
    return service.get_policy(scope_type, scope_id)


class PolicyUpsertBody(BaseModel):
    models_allow: list[str] | None = None
    tools_allow: list[str] | None = None
    sources_allow: list[str] | None = None
    daily_token_limit: int | None = None
    daily_request_limit: int | None = None
    features: dict[str, bool] | None = None


@router.put("/policies/{scope_type}/{scope_id}")
def put_policy(scope_type: str, scope_id: int, body: PolicyUpsertBody,
               admin: Principal = Depends(require_role("admin"))):
    fields = body.model_dump(exclude_unset=True)
    try:
        return service.upsert_policy(scope_type, scope_id,
                                     updated_by=admin.email, **fields)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from None


@router.get("/effective-policy/{user_id}")
def effective_policy(user_id: int):
    """Resolve what a given user can actually do right now — the 'why' behind a
    grant, useful for debugging inheritance in the dashboard."""
    users = {u["id"]: u for u in service.list_users()}
    u = users.get(user_id)
    if not u:
        raise HTTPException(status_code=404, detail="no such user")
    principal = Principal(user_id=u["id"], email=u["email"], role=u["role"],
                          org_id=u["org_id"], dept_id=u["dept_id"],
                          team_id=u["team_id"])
    eff = resolve_effective_policy(principal)
    return {"user": u, "effective_policy": eff.as_dict(),
            "usage_today": usage_today(u["email"])}


# --- read views (reuse the evidence layer) ---------------------------------

@router.get("/audit")
def audit(days: int = 90, limit: int = 200):
    from datetime import datetime, timedelta, timezone
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = evidence.query(since=since, limit=limit)
    return {"count": len(rows), "interactions": rows}


@router.get("/analytics")
def analytics(days: int = 30):
    return {"overview": evidence.overview(days=days),
            "confabulation": evidence.confabulation_rate(days=days)}
