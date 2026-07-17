"""Database. Postgres + pgvector — one store for the evidence and the embeddings.

A separate vector service (Pinecone, Weaviate) would buy nothing here and cost an
operational dependency. pgvector keeps the corpus and the audit trail in the same
transaction boundary, which matters: an evidence record that cites a chunk should
not be able to outlive the chunk it cites.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_URL

engine = create_engine(DATABASE_URL, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False, future=True)


class Base(DeclarativeBase):
    pass


def session():
    return SessionLocal()


def init():
    """Create the extension and the tables. Idempotent."""
    from sqlalchemy import text

    from . import models  # noqa: F401 — registers the evidence mappers
    from .auth import models as _auth_models  # noqa: F401 — users
    from .authz import models as _authz_models  # noqa: F401 — org/dept/team/policy

    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)

    # create_all() never ALTERs an existing table, and `interactions` predates the
    # tenancy columns. Add them in place so existing evidence is preserved rather
    # than dropped. Idempotent; safe on every boot. (A real deployment would run
    # Alembic here — see docs/Architecture-TO-BE.md, pending work.)
    with engine.begin() as conn:
        conn.execute(text(
            "ALTER TABLE interactions "
            "ADD COLUMN IF NOT EXISTS org_id INTEGER, "
            "ADD COLUMN IF NOT EXISTS user_id INTEGER"))
