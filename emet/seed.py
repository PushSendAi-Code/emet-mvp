"""First-boot bootstrap: one org, one dept, one team, one admin.

Idempotent and conservative — it does nothing if any user already exists, so it
never clobbers real accounts. The seeded admin password comes from the environment
(EMET_ADMIN_PASSWORD) and defaults to a value that is meant to be changed. The
existing demo identity (sarah@acme.com) is created as a plain user so the current
console flows keep working under the new auth.
"""
from sqlalchemy import func, select

from .auth.models import User
from .auth.passwords import hash_password
from .authz.models import Department, Organization, Policy, Team
from .config import SEED_ADMIN_EMAIL, SEED_ADMIN_PASSWORD
from .db import session


def ensure_seed() -> dict:
    with session() as s:
        if s.execute(select(func.count()).select_from(User)).scalar():
            return {"seeded": False, "reason": "users already exist"}

        org = Organization(name="Acme Bank")
        s.add(org)
        s.flush()

        dept = Department(org_id=org.id, name="Retail Banking")
        s.add(dept)
        s.flush()

        team = Team(dept_id=dept.id, name="Lending Ops")
        s.add(team)
        s.flush()

        s.add(User(
            email=SEED_ADMIN_EMAIL, password_hash=hash_password(SEED_ADMIN_PASSWORD),
            role="admin", display_name="Platform Admin", org_id=org.id))

        # The demo user the current console already speaks as, now a real account.
        s.add(User(
            email="sarah@acme.com", password_hash=hash_password("sarah"),
            role="user", display_name="Sarah (Lending Ops)",
            org_id=org.id, dept_id=dept.id, team_id=team.id))

        # A permissive org baseline: everything the catalogue offers, sane caps.
        # Admins tighten from here per department/team/user in the dashboard.
        s.add(Policy(
            scope_type="org", scope_id=org.id,
            daily_request_limit=500, daily_token_limit=2_000_000,
            features={}, updated_by="seed"))

        s.commit()
        return {"seeded": True, "org_id": org.id, "dept_id": dept.id,
                "team_id": team.id, "admin": SEED_ADMIN_EMAIL}
