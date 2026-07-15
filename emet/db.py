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

    from . import models  # noqa: F401 — registers the mappers

    with engine.begin() as conn:
        conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(engine)
