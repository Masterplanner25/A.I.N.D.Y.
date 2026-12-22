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


# ── Proposals: a change the agent suggests, for the owner to answer (§7.11, step d) ─────────────────────────────────

PROPOSAL_OPEN = "open"
PROPOSAL_ACCEPTED = "accepted"
PROPOSAL_DISMISSED = "dismissed"
PROPOSAL_STALE = "stale"  # what it was about changed before it was answered (decision 3: no clock)
PROPOSAL_KINDS = ("new_strategy", "conclude_strategy")  # AGENT_DOMAIN_ACCESS_SPEC decision 2


class PlanProposal(Base):
    """One change the agent proposes. Nothing applies until the owner accepts it, which opens the review with the
    change staged (decision 1); confirming the review records the refinement and names it here."""

    __tablename__ = "plan_proposals"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()), index=True)
    masterplan_id = Column(Integer, ForeignKey("master_plans.id"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    source = Column(String(16), nullable=False, default="agent")
    kind = Column(String(24), nullable=False)
    # What it is about, so the same proposal is not made twice: `new:<objective>:<name>` or `conclude:<strategy>`.
    proposal_key = Column(String(400), nullable=False, index=True)
    # One change in the review's own format ({"op": ...}), so the review checks and applies it unchanged.
    change = Column(JSON, nullable=False)
    why = Column(Text, nullable=False)
    # What it was read from: for a conclude, the strategy's task counts, which decide whether a dismissal stands.
    evidence = Column(JSON, nullable=True)
    status = Column(String(12), nullable=False, default=PROPOSAL_OPEN, index=True)
    # The owner's note on a dismissal, which the agent is shown.
    note = Column(Text, nullable=True)
    refinement_id = Column(String, ForeignKey("plan_refinements.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc),
                        server_default=func.now(), nullable=False)
    decided_at = Column(DateTime(timezone=True), nullable=True)
