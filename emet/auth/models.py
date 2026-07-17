"""The User table.

Placement in the hierarchy is by nullable foreign key: every user belongs to an
Organization; department and team are optional (a user can sit directly under the
org, or under a department with no team). Those columns are what the Policy Engine
walks to resolve an effective policy — see emet/authz/resolver.py.
"""
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from ..db import Base


def _now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(200), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(300), default="")
    display_name: Mapped[str] = mapped_column(String(200), default="")

    # "admin" | "user". Coarse RBAC: gates who may reach the admin surfaces.
    # Fine-grained capability is the Policy Engine's job, not this column's.
    role: Mapped[str] = mapped_column(String(20), default="user", index=True)

    org_id: Mapped[int | None] = mapped_column(
        ForeignKey("organizations.id", ondelete="SET NULL"), index=True)
    dept_id: Mapped[int | None] = mapped_column(
        ForeignKey("departments.id", ondelete="SET NULL"), index=True)
    team_id: Mapped[int | None] = mapped_column(
        ForeignKey("teams.id", ondelete="SET NULL"), index=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now)
