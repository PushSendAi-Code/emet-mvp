"""Org hierarchy + policy storage.

    Organization
       └── Department
              └── Team
                     └── User      (users live in emet/auth/models.py)

A `Policy` row attaches to any level via (scope_type, scope_id). Null allow-list
columns mean "inherit from the parent"; a set value means "constrain to this".
The merge semantics live in resolver.py — the tables here are deliberately dumb
storage.
"""
from datetime import datetime, timezone

from sqlalchemy import (JSON, DateTime, ForeignKey, Integer, String,
                        UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


def _now():
    return datetime.now(timezone.utc)


class Organization(Base):
    __tablename__ = "organizations"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class Department(Base):
    __tablename__ = "departments"
    id: Mapped[int] = mapped_column(primary_key=True)
    org_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    __table_args__ = (UniqueConstraint("org_id", "name", name="uq_dept_org_name"),)


class Team(Base):
    __tablename__ = "teams"
    id: Mapped[int] = mapped_column(primary_key=True)
    dept_id: Mapped[int] = mapped_column(
        ForeignKey("departments.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    __table_args__ = (UniqueConstraint("dept_id", "name", name="uq_team_dept_name"),)


class Policy(Base):
    """One policy, bound to a scope. At most one row per (scope_type, scope_id).

    A null allow-list = inherit. A set allow-list = narrow the parent's set to this
    (a child can never widen beyond its parent — see resolver.py). Numeric limits
    are clamped to the tightest value along the chain. `features` is a name->bool
    dict; a feature survives only if enabled at every level that mentions it.
    """
    __tablename__ = "policies"

    id: Mapped[int] = mapped_column(primary_key=True)
    scope_type: Mapped[str] = mapped_column(String(20), index=True)  # org|dept|team|user
    scope_id: Mapped[int] = mapped_column(Integer, index=True)

    models_allow: Mapped[list | None] = mapped_column(JSON, default=None)
    tools_allow: Mapped[list | None] = mapped_column(JSON, default=None)
    sources_allow: Mapped[list | None] = mapped_column(JSON, default=None)

    daily_token_limit: Mapped[int | None] = mapped_column(Integer, default=None)
    daily_request_limit: Mapped[int | None] = mapped_column(Integer, default=None)

    features: Mapped[dict] = mapped_column(JSON, default=dict)  # {"export_evidence": false}

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, onupdate=_now)
    updated_by: Mapped[str] = mapped_column(String(200), default="")

    __table_args__ = (
        UniqueConstraint("scope_type", "scope_id", name="uq_policy_scope"),
    )
