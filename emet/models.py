"""The evidence schema.

This is the product. Everything else in Emet exists to write correct rows into
these tables, and the whole commercial thesis rests on one line from the research:

    Detection is becoming a commodity. Evidence that detection ran is not.

Design rules, and they are not negotiable:

1. APPEND-ONLY. An Interaction is never updated after it is written. A human's
   later judgement about it goes in `Review`, as a new fact, not as a mutation of
   the old one. An audit trail you can edit is not an audit trail.

2. RECORD WHAT RAN, NOT WHAT WAS ASKED FOR. `model_attested` is the id the
   provider reported. `model_requested` is what policy selected. They are stored
   separately and compared, because a silent model substitution is precisely the
   class of failure this system exists to catch.

3. LOG THE BLOCKS. A block that isn't logged is a feature; a block that is logged
   is a control. Refused requests get a row too — they are the only *preventive*
   evidence Emet produces.
"""
from datetime import datetime, timezone

from pgvector.sqlalchemy import Vector
from sqlalchemy import (JSON, Boolean, DateTime, Float, ForeignKey, Integer,
                        String, Text)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .config import EMBED_DIM
from .db import Base


def _now():
    return datetime.now(timezone.utc)


class Interaction(Base):
    """One AI interaction, start to finish. The unit of evidence."""

    __tablename__ = "interactions"

    id: Mapped[int] = mapped_column(primary_key=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now,
                                         index=True)
    user: Mapped[str] = mapped_column(String(200), index=True, default="unknown")

    # --- tenancy (nullable: pre-auth rows and extension/system paths have none) ---
    # org_id is the tenant boundary; the examiner view scopes to it. user_id ties a
    # row to the authenticated principal, independent of the email string in `user`.
    org_id: Mapped[int | None] = mapped_column(Integer, index=True, default=None)
    user_id: Mapped[int | None] = mapped_column(Integer, index=True, default=None)

    # --- what was asked, after redaction. The raw text never lands here. ---
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text, default="")

    # --- attestation ---
    assistant: Mapped[str] = mapped_column(String(120), default="")   # policy label
    provider: Mapped[str] = mapped_column(String(40), default="")
    model_requested: Mapped[str] = mapped_column(String(200), default="")
    model_attested: Mapped[str] = mapped_column(String(200), default="")
    # False when the provider ran something other than what we asked for. Rare,
    # and always worth a second look.
    attested: Mapped[bool] = mapped_column(Boolean, default=False)

    # --- policy ---
    blocked: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    block_reason: Mapped[str] = mapped_column(Text, default="")
    # [{"entity": "PERSON", "count": 2}, ...] — what we stopped leaving the building
    redactions: Mapped[list] = mapped_column(JSON, default=list)

    # --- verification ---
    # [{"id": "S1", "doc": ..., "section": ..., "similarity": ...}, ...]
    sources: Mapped[list] = mapped_column(JSON, default=list)
    truth_score: Mapped[int] = mapped_column(Integer, default=0)
    # Verified / Partial / Unsupported / No source. The band is what a human acts
    # on; the score is a secondary detail until it is calibrated (see M5).
    band: Mapped[str] = mapped_column(String(20), default="", index=True)
    flagged: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    flag_reason: Mapped[str] = mapped_column(Text, default="")
    signals: Mapped[dict] = mapped_column(JSON, default=dict)

    # --- cost & latency ---
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)

    claims: Mapped[list["Claim"]] = relationship(
        back_populates="interaction", cascade="all, delete-orphan")
    reviews: Mapped[list["Review"]] = relationship(
        back_populates="interaction", cascade="all, delete-orphan")


class Claim(Base):
    """One atomic claim and the verdict against the retrieved sources.

    This table is the differentiated artifact. Purview, Netskope, and WitnessAI
    can all tell an examiner that a prompt happened; none of them can produce a
    row that says "this specific sentence was not supported by your own policy."
    """

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(primary_key=True)
    interaction_id: Mapped[int] = mapped_column(
        ForeignKey("interactions.id", ondelete="CASCADE"), index=True)
    idx: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    # SUPPORTED | PARTIAL | UNSUPPORTED | NOT_ASSESSED
    #
    # NOT_ASSESSED is load-bearing and must never be conflated with UNSUPPORTED.
    # In the prototype a truncated verifier response defaulted missing verdicts to
    # UNSUPPORTED, so a good answer scored 37 and got BLOCKED — a parse error
    # impersonating a caught lie. For this product that is the worst possible
    # failure mode. Absence of a verdict is missing evidence, not evidence of
    # fabrication, and it never trips the gate.
    verdict: Mapped[str] = mapped_column(String(20), index=True)
    source_ids: Mapped[list] = mapped_column(JSON, default=list)

    interaction: Mapped[Interaction] = relationship(back_populates="claims")


class Review(Base):
    """Human oversight: who looked, what they decided, what they overrode.

    ISO 42001 A.8.4 — override records are the first evidence an auditor asks for,
    and Emet had none. Appended, never merged into the Interaction it concerns.
    """

    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)
    interaction_id: Mapped[int] = mapped_column(
        ForeignKey("interactions.id", ondelete="CASCADE"), index=True)
    ts: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    reviewer: Mapped[str] = mapped_column(String(200))
    decision: Mapped[str] = mapped_column(String(40))  # accepted | overridden | escalated
    note: Mapped[str] = mapped_column(Text, default="")

    interaction: Mapped[Interaction] = relationship(back_populates="reviews")


class Chunk(Base):
    """A passage of an approved source, and its embedding.

    Retrieval is not a feature of verification — it is what makes verification
    possible. You cannot check a claim without a ground truth to check it against.
    """

    __tablename__ = "chunks"

    id: Mapped[int] = mapped_column(primary_key=True)
    doc: Mapped[str] = mapped_column(String(300), index=True)
    title: Mapped[str] = mapped_column(String(300), default="")
    section: Mapped[str] = mapped_column(String(300), default="")
    text: Mapped[str] = mapped_column(Text)
    authority: Mapped[float] = mapped_column(Float, default=0.7)
    embedding: Mapped[list[float]] = mapped_column(Vector(EMBED_DIM))
