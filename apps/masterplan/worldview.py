import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Date, DateTime, ForeignKey, String, Text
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
