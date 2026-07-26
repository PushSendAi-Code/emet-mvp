"""Database. Postgres + pgvector — one store for the evidence and the embeddings.

A separate vector service (Pinecone, Weaviate) would buy nothing here and cost an
operational dependency. pgvector keeps the corpus and the audit trail in the same
transaction boundary, which matters: an evidence record that cites a chunk should
not be able to outlive the chunk it cites.
"""
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_URL

# Hosted Postgres (Neon, Supabase, RDS) requires TLS. psycopg reads sslmode from the
# URL query string; managed providers usually append ?sslmode=require already, but if
# a bare URL is supplied for a non-local host we default it on rather than fail with a
# confusing "server closed the connection" at first query.
_url = DATABASE_URL
if "sslmode=" not in _url and not any(
    h in _url for h in ("@localhost", "@127.0.0.1", "@db:", "@emet-db")
):
    _url += ("&" if "?" in _url else "?") + "sslmode=require"

# pool_recycle keeps long-idle connections from being reaped by the provider mid-query;
# managed Postgres commonly drops idle connections after a few minutes.
engine = create_engine(_url, pool_pre_ping=True, pool_recycle=300, future=True)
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
