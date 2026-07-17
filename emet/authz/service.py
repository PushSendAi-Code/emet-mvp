"""Admin operations — the ONLY writer of org/user/policy state.

The admin dashboard calls these; it never touches the tables directly and never
mutates `policy.STATE`. Every policy change lands as a `Policy` row that the
resolver reads on the next request, so "configure a policy" and "enforce a policy"
are the same object observed at two times.
"""
from sqlalchemy import select

from ..auth.models import User
from ..auth.passwords import hash_password
from ..db import session
from . import catalogue
from .models import Department, Organization, Policy, Team

# --- Org hierarchy ---------------------------------------------------------


def create_org(name: str) -> dict:
    with session() as s:
        org = Organization(name=name.strip())
        s.add(org)
        s.commit()
        return {"id": org.id, "name": org.name}


def create_department(org_id: int, name: str) -> dict:
    with session() as s:
        d = Department(org_id=org_id, name=name.strip())
        s.add(d)
        s.commit()
        return {"id": d.id, "org_id": d.org_id, "name": d.name}


def create_team(dept_id: int, name: str) -> dict:
    with session() as s:
        t = Team(dept_id=dept_id, name=name.strip())
        s.add(t)
        s.commit()
        return {"id": t.id, "dept_id": t.dept_id, "name": t.name}


def org_tree() -> list[dict]:
    """The full Org -> Dept -> Team nesting, for the admin dashboard's tree view."""
    with session() as s:
        orgs = s.execute(select(Organization)).scalars().all()
        depts = s.execute(select(Department)).scalars().all()
        teams = s.execute(select(Team)).scalars().all()
    by_dept = {}
    for t in teams:
        by_dept.setdefault(t.dept_id, []).append({"id": t.id, "name": t.name})
    by_org = {}
    for d in depts:
        by_org.setdefault(d.org_id, []).append(
            {"id": d.id, "name": d.name, "teams": by_dept.get(d.id, [])})
    return [{"id": o.id, "name": o.name, "departments": by_org.get(o.id, [])}
            for o in orgs]


# --- Users -----------------------------------------------------------------


def list_users() -> list[dict]:
    with session() as s:
        users = s.execute(select(User).order_by(User.id)).scalars().all()
        return [_user_dict(u) for u in users]


def create_user(*, email: str, password: str, role: str = "user",
                display_name: str = "", org_id: int | None = None,
                dept_id: int | None = None, team_id: int | None = None) -> dict:
    with session() as s:
        u = User(email=email.lower().strip(), password_hash=hash_password(password),
                 role=role, display_name=display_name, org_id=org_id,
                 dept_id=dept_id, team_id=team_id)
        s.add(u)
        s.commit()
        return _user_dict(u)


def assign_user(user_id: int, *, org_id=..., dept_id=..., team_id=...) -> dict:
    """Move a user in the hierarchy. Sentinel `...` = leave unchanged; None = clear."""
    with session() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ValueError(f"no user {user_id}")
        if org_id is not ...:
            u.org_id = org_id
        if dept_id is not ...:
            u.dept_id = dept_id
        if team_id is not ...:
            u.team_id = team_id
        s.commit()
        return _user_dict(u)


def set_role(user_id: int, role: str) -> dict:
    if role not in ("admin", "user"):
        raise ValueError("role must be 'admin' or 'user'")
    with session() as s:
        u = s.get(User, user_id)
        if u is None:
            raise ValueError(f"no user {user_id}")
        u.role = role
        s.commit()
        return _user_dict(u)


def _user_dict(u: User) -> dict:
    return {"id": u.id, "email": u.email, "display_name": u.display_name,
            "role": u.role, "org_id": u.org_id, "dept_id": u.dept_id,
            "team_id": u.team_id, "is_active": u.is_active}


# --- Policies --------------------------------------------------------------

_LIST_FIELDS = ("models_allow", "tools_allow", "sources_allow")
_INT_FIELDS = ("daily_token_limit", "daily_request_limit")


def get_policy(scope_type: str, scope_id: int) -> dict:
    with session() as s:
        p = s.execute(
            select(Policy).where(Policy.scope_type == scope_type,
                                 Policy.scope_id == scope_id)
        ).scalar_one_or_none()
    return _policy_dict(scope_type, scope_id, p)


def upsert_policy(scope_type: str, scope_id: int, *, updated_by: str = "",
                  **fields) -> dict:
    """Create or update the single policy row for a scope. Unknown keys ignored."""
    if scope_type not in ("org", "dept", "team", "user"):
        raise ValueError("scope_type must be org|dept|team|user")
    allowed_keys = set(_LIST_FIELDS) | set(_INT_FIELDS) | {"features"}
    with session() as s:
        p = s.execute(
            select(Policy).where(Policy.scope_type == scope_type,
                                 Policy.scope_id == scope_id)
        ).scalar_one_or_none()
        if p is None:
            p = Policy(scope_type=scope_type, scope_id=scope_id)
            s.add(p)
        for k, v in fields.items():
            if k in allowed_keys:
                setattr(p, k, v)
        p.updated_by = updated_by
        s.commit()
        return _policy_dict(scope_type, scope_id, p)


def _policy_dict(scope_type: str, scope_id: int, p: Policy | None) -> dict:
    if p is None:
        return {"scope_type": scope_type, "scope_id": scope_id, "exists": False,
                "models_allow": None, "tools_allow": None, "sources_allow": None,
                "daily_token_limit": None, "daily_request_limit": None,
                "features": {}}
    return {"scope_type": p.scope_type, "scope_id": p.scope_id, "exists": True,
            "models_allow": p.models_allow, "tools_allow": p.tools_allow,
            "sources_allow": p.sources_allow,
            "daily_token_limit": p.daily_token_limit,
            "daily_request_limit": p.daily_request_limit,
            "features": p.features or {},
            "updated_by": p.updated_by,
            "updated_at": p.updated_at.isoformat() if p.updated_at else None}


def capability_catalogue() -> dict:
    """What CAN be granted. The admin UI builds its controls from this."""
    return {"models": catalogue.ALL_MODELS, "tools": catalogue.ALL_TOOLS,
            "sources": catalogue.ALL_SOURCES, "features": catalogue.ALL_FEATURES}
