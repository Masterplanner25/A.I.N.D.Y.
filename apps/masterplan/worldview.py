import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID

from AINDY.db.database import Base


class Position(Base):
    """Something the person holds, in one sentence (WORLDVIEW_AND_KNOWLEDGE_SPEC §4.1; decisions 2026-12-23).

    Proposed from their writing or stated by them, and decided by them: `held`, `denied` or `skipped`. A held one can
    be `abandoned` later and is kept, never deleted. A denied one is never proposed or used again (`position_key`).
    Feeds the loop (the planner, the drafter), never the score (§5.5 of the spec; a test guards it)."""

    __tablename__ = "positions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    statement = Column(Text, nullable=False)
    position_key = Column(String(400), nullable=False, index=True)
    status = Column(String(16), nullable=False, default="proposed", server_default="proposed", index=True)
    source = Column(String(16), nullable=False, default="stated", server_default="stated")  # writing | stated
    first_stated = Column(Date, nullable=True)
    last_developed = Column(Date, nullable=True)
    decided_at = Column(DateTime(timezone=True), nullable=True)
    #: When it was last compared with the earlier positions (phase D). Null, or older than its newest evidence: due.
    challenges_checked_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class PositionEvidence(Base):
    """A passage that states or develops a position: the provenance (§4.1). Filled from phase B, when positions are
    proposed from the person's published writing."""

    __tablename__ = "position_evidence"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    position_id = Column(UUID(as_uuid=True), ForeignKey("positions.id", ondelete="CASCADE"), nullable=False, index=True)
    memory_node_id = Column(String, nullable=True, index=True)
    piece_url = Column(Text, nullable=True)
    piece_title = Column(Text, nullable=True)
    quote = Column(Text, nullable=False)
    published_on = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class PositionChallenge(Base):
    """A later position that pushes against an earlier one (WORLDVIEW_AND_KNOWLEDGE_SPEC §4.2, phase D): a question for
    the person, never a change of state by itself. `open` until they answer: `changed` (the earlier is abandoned, the
    later held), `both`, or `earlier` (they still hold the earlier one). `unrelated` was never asked: read in
    their pieces, the two did not answer the same question. A pair is asked about once."""

    __tablename__ = "position_challenges"
    __table_args__ = (UniqueConstraint("earlier_id", "later_id", name="uq_position_challenges_pair"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    earlier_id = Column(UUID(as_uuid=True), ForeignKey("positions.id", ondelete="CASCADE"), nullable=False, index=True)
    later_id = Column(UUID(as_uuid=True), ForeignKey("positions.id", ondelete="CASCADE"), nullable=False, index=True)
    why = Column(Text, nullable=False)
    status = Column(String(16), nullable=False, default="open", server_default="open", index=True)
    decided_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)


class WorldviewRead(Base):
    """One published piece read for positions (WORLDVIEW_AND_KNOWLEDGE_SPEC phase B): which pieces are done, how many
    positions each gave, and what the model call spent. A piece with a row is not read again."""

    __tablename__ = "worldview_reads"
    __table_args__ = (UniqueConstraint("user_id", "piece_key", name="uq_worldview_reads_user_piece"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    piece_key = Column(String(128), nullable=False)
    piece_title = Column(Text, nullable=True)
    found = Column(Integer, nullable=False, default=0, server_default="0")
    kept = Column(Integer, nullable=False, default=0, server_default="0")
    model = Column(String(64), nullable=True)
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    read_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False)
