"""A refinement of the plan, recorded: what changed, why, and what prompted it.

`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.2 (built 2026-12-20, decision 8 step a). §4 of that spec: *a refinement is
an event, not a mutation*. The moves that change a plan in place (a strategy added, started, judged, rehomed,
rescheduled; tasks attached; a phase closed or reopened; the target date moved) each write one row here, so
the series of what was tried and what replaced it is kept beside the plan it changed. Append-only: nothing
updates or deletes a row.
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import UUID

from AINDY.db.database import Base

KIND_REFINE = "refine"
KIND_REVISE = "revise"

# What prompted it. `owner` is a move the person made unprompted; the others are a proposal they confirmed.
TRIGGERS = ("owner", "phase_advance", "pace", "divergence", "agent")


class PlanRefinement(Base):
    __tablename__ = "plan_refinements"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    masterplan_id = Column(Integer, ForeignKey("master_plans.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    kind = Column(String(8), nullable=False, default=KIND_REFINE)
    trigger = Column(String(16), nullable=False, default="owner")
    # The person's words: why. Optional on a single move, required in the review (decision 3).
    reason = Column(Text, nullable=True)
    # What prompted it: the phase that closed, the pace drift. Empty for an unprompted move.
    evidence = Column(JSON, nullable=True)
    # One entry per change: {"kind", "target_id", "label", "from", "to"}.
    changes = Column(JSON, nullable=False, default=list)
    # Python-side too, to the microsecond: two moves in one second must still read in order.
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        server_default=func.now(), nullable=False)
