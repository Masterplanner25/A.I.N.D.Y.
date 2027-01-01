"""Masterplan app ORM models."""

from apps.masterplan.capacity import CapacityDeclaration
from apps.masterplan.goal_state import GoalState
from apps.masterplan.goals import Goal, GoalCheckIn, GoalObjective
from apps.masterplan.masterplan import GenesisSessionDB, MasterPlan
from apps.masterplan.plan_refinements import PlanProposal, PlanRefinement
from apps.masterplan.strategy_layer import PlanObjective, PlanPhase, PlanStrategy
from apps.masterplan.worldview import Position, PositionChallenge, PositionEvidence, WorldviewRead
from apps.masterplan.work_model import (
    ResolutionAnswer,
    ResolutionClaim,
    ResolutionRun,
    Work,
    WorkDraft,
    WorkLink,
    WorkObjective,
    WorkPresence,
    WorkProposalDismissal,
    WorkRevision,
)
from apps.masterplan.market_model import (
    MarketEntity,
    MarketEvidence,
    MarketProposal,
    MarketRevision,
    MarketSegment,
    SegmentWork,
)

__all__ = [
    "CapacityDeclaration",
    "GenesisSessionDB",
    "Goal",
    "GoalCheckIn",
    "GoalObjective",
    "GoalState",
    "MarketEntity",
    "MarketEvidence",
    "MarketProposal",
    "MarketRevision",
    "MarketSegment",
    "MasterPlan",
    "PlanObjective",
    "PlanPhase",
    "PlanProposal",
    "PlanRefinement",
    "PlanStrategy",
    "Position",
    "PositionChallenge",
    "PositionEvidence",
    "WorldviewRead",
    "ResolutionAnswer",
    "ResolutionClaim",
    "ResolutionRun",
    "SegmentWork",
    "Work",
    "WorkDraft",
    "WorkLink",
    "WorkObjective",
    "WorkPresence",
    "WorkProposalDismissal",
    "WorkRevision",
]


def register_models() -> None:
    return None
