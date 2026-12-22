"""The agent's proposals for the plan (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.11, step (d); `AGENT_DOMAIN_ACCESS_SPEC`
§3.3 and phase C).

The agent never changes the plan. It proposes one change at a time, a new strategy or a strategy concluded
(`AGENT_DOMAIN_ACCESS_SPEC` decision 2), each with why. The owner answers on the MasterPlan page: accepting opens the
review with the change staged and the why as a reason to edit (decision 1), so a change the agent proposed is confirmed
the way the owner's own are; dismissing closes it, with a note the agent is shown.

The decisions taken 2026-12-21:
- a dismissed proposal is not made again: the same strategy concluded, or the same name under the same objective,
  unless the strategy's tasks have changed since (decision 2), as the rule's conclude does;
- no clock: an open proposal goes `stale` when what it is about changes (decision 3);
- at most three open per plan (decision 4);
- where the rule already asks to conclude a strategy, the agent's conclude is shown on the rule's card (decision 5).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from apps.masterplan.masterplan import MasterPlan
from apps.masterplan.plan_refinements import (
    PROPOSAL_ACCEPTED,
    PROPOSAL_DISMISSED,
    PROPOSAL_OPEN,
    PROPOSAL_STALE,
    PlanProposal,
)
from apps.masterplan.strategy_layer import PlanObjective, PlanPhase, PlanStrategy

MAX_OPEN = 3
WHY_MAX = 600
NOTE_MAX = 600
DISMISSED_SHOWN_DAYS = 90
OUTCOMES = ("worked", "did_not_work", "inconclusive")
LIVE = ("proposed", "active")
KIND_ALIASES = {"new_strategy": "new_strategy", "strategy": "new_strategy", "add_strategy": "new_strategy",
                "conclude_strategy": "conclude_strategy", "conclude": "conclude_strategy"}


class ProposalRefused(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _norm(text: Any) -> str:
    return " ".join(str(text or "").split())


def _uid(user_id: Any):
    from AINDY.platform_layer.user_ids import parse_user_id

    return parse_user_id(user_id)


def _active_plan(db: Session, user_id: Any) -> MasterPlan | None:
    return (
        db.query(MasterPlan)
        .filter(MasterPlan.user_id == _uid(user_id), MasterPlan.is_active.is_(True))
        .first()
    )


def _find(rows: list, ref: Any):
    """A row named by id or by name (the agent is shown both)."""
    ref = _norm(ref)
    if not ref:
        return None
    return next((r for r in rows if r.id == ref), None) or next(
        (r for r in rows if _norm(r.name).lower() == ref.lower()), None)


def _counts(db: Session, plan: MasterPlan, strategy_id: str) -> dict[str, int]:
    from apps.masterplan.services.phase_advance import strategy_task_counts

    c = strategy_task_counts(db, masterplan_id=plan.id, user_id=plan.user_id).get(strategy_id) or {}
    return {"tasks_total": int(c.get("total") or 0), "tasks_completed": int(c.get("completed") or 0)}


def serialize(row: PlanProposal) -> dict[str, Any]:
    return {
        "id": row.id,
        "masterplan_id": row.masterplan_id,
        "kind": row.kind,
        "change": dict(row.change or {}),
        "why": row.why,
        "evidence": row.evidence or None,
        "status": row.status,
        "note": row.note,
        "refinement_id": row.refinement_id,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "decided_at": row.decided_at.isoformat() if row.decided_at else None,
    }


# ── staleness (decision 3) ───────────────────────────────────────────────────────────────────────────────────────

def refresh(db: Session, plan: MasterPlan) -> None:
    """Close the open proposals whose subject changed: the plan is no longer the active one (a revise made a new
    version), the strategy to conclude is no longer live, or a strategy of the proposed name now exists."""
    rows = db.query(PlanProposal).filter(PlanProposal.masterplan_id == plan.id,
                                         PlanProposal.status == PROPOSAL_OPEN).all()
    if not rows:
        return
    strategies = db.query(PlanStrategy).filter(PlanStrategy.masterplan_id == plan.id).all()
    names = {_norm(s.name).lower() for s in strategies}
    by_id = {s.id: s for s in strategies}
    changed = False
    for row in rows:
        change = row.change or {}
        gone = not plan.is_active
        if row.kind == "conclude_strategy":
            target = by_id.get(str(change.get("strategy_id")))
            gone = gone or target is None or target.status != "active"
        elif row.kind == "new_strategy":
            gone = gone or _norm(change.get("name")).lower() in names
        if gone:
            row.status, row.decided_at = PROPOSAL_STALE, _now()
            changed = True
    if changed:
        db.commit()


# ── the agent's half ─────────────────────────────────────────────────────────────────────────────────────────────

def propose(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    """Store one proposal for the owner to answer, or say why not. Never raises for a refusal: the agent's run reads
    the reason and goes on."""
    try:
        return _propose(db, user_id, dict(args or {}))
    except ProposalRefused as exc:
        return {"proposed": False, "proposal_id": None, "reason": str(exc)}


def _propose(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    from apps.masterplan.services.plan_refine import RefineRefused, _check, _Plan

    plan = _active_plan(db, user_id)
    if plan is None:
        raise ProposalRefused("the user has no active plan to propose a change to")
    refresh(db, plan)

    kind = KIND_ALIASES.get(_norm(args.get("kind")).lower())
    if kind is None:
        raise ProposalRefused("kind is new_strategy or conclude_strategy")
    why = _norm(args.get("why"))[:WHY_MAX]
    if not why:
        raise ProposalRefused("say why, in a sentence or two: the user decides from it")

    strategies = db.query(PlanStrategy).filter(PlanStrategy.masterplan_id == plan.id).all()
    if kind == "new_strategy":
        change, key, evidence = _new_strategy(db, plan, strategies, args)
    else:
        change, key, evidence = _conclude(db, plan, strategies, args)

    waiting = db.query(PlanProposal).filter(PlanProposal.masterplan_id == plan.id,
                                            PlanProposal.status == PROPOSAL_OPEN)
    same = waiting.filter(PlanProposal.proposal_key == key).first()
    if same is not None:
        return {"proposed": False, "proposal_id": same.id, "reason": "already proposed; it is waiting for the user"}
    dismissed = (
        db.query(PlanProposal)
        .filter(PlanProposal.masterplan_id == plan.id, PlanProposal.proposal_key == key,
                PlanProposal.status == PROPOSAL_DISMISSED)
        .order_by(PlanProposal.decided_at.desc())
        .first()
    )
    if dismissed is not None and _dismissal_stands(dismissed, evidence):
        note = f": {dismissed.note}" if dismissed.note else ""
        raise ProposalRefused(f"the user dismissed this on {dismissed.decided_at:%Y-%m-%d}{note}")
    if waiting.count() >= MAX_OPEN:
        raise ProposalRefused(f"{MAX_OPEN} proposals are already waiting for the user; propose more once they answer")

    try:
        _check(_Plan(db, plan, plan.user_id), 0, change)
    except RefineRefused as exc:
        raise ProposalRefused(str(exc).split(": ", 1)[-1]) from exc

    row = PlanProposal(masterplan_id=plan.id, user_id=plan.user_id, source="agent", kind=kind, proposal_key=key,
                       change=change, why=why, evidence=evidence or None, status=PROPOSAL_OPEN)
    db.add(row)
    db.commit()
    return {"proposed": True, "proposal_id": row.id,
            "reason": "waiting for the user to answer on the MasterPlan page"}


def _new_strategy(db: Session, plan: MasterPlan, strategies: list, args: dict):
    name = _norm(args.get("name"))[:300]
    if not name:
        raise ProposalRefused("a new strategy needs a name")
    existing = next((s for s in strategies if _norm(s.name).lower() == name.lower()), None)
    if existing is not None:
        if existing.status in LIVE:
            raise ProposalRefused(f"{existing.name!r} is already on the plan ({existing.status})")
        raise ProposalRefused(f"{existing.name!r} was tried and ended ({existing.outcome or existing.status})")
    objectives = db.query(PlanObjective).filter(PlanObjective.masterplan_id == plan.id).all()
    phases = db.query(PlanPhase).filter(PlanPhase.masterplan_id == plan.id).all()
    objective = _find(objectives, args.get("objective"))
    if args.get("objective") and objective is None:
        raise ProposalRefused(f"no objective {args.get('objective')!r} on the plan; use one of its objective_ids")
    phase = _find(phases, args.get("phase"))
    if args.get("phase") and phase is None:
        raise ProposalRefused(f"no phase {args.get('phase')!r} on the plan; use one of its phase_ids")
    tasks = [_norm(t.get("name") if isinstance(t, dict) else t)[:300] for t in (args.get("tasks") or [])]
    change = {"op": "add_strategy", "name": name, "objective_id": objective.id if objective else None,
              "phase_id": phase.id if phase else None, "origin": "planned"}
    description = _norm(args.get("description"))[:1000]
    if description:
        change["description"] = description
    if tasks:
        change["tasks"] = [{"name": t} for t in tasks if t]
    key = f"new:{objective.id if objective else ''}:{name.lower()}"
    return change, key, None


def _conclude(db: Session, plan: MasterPlan, strategies: list, args: dict):
    strategy = _find(strategies, args.get("strategy_id") or args.get("strategy"))
    if strategy is None:
        raise ProposalRefused("no such strategy on the plan; use one of its strategy_ids")
    if strategy.status != "active":
        raise ProposalRefused(f"{strategy.name!r} is {strategy.status}; only an active strategy concludes")
    outcome = _norm(args.get("outcome")).lower()
    if outcome not in OUTCOMES:
        raise ProposalRefused(f"outcome is one of {list(OUTCOMES)}")
    change = {"op": "conclude", "strategy_id": strategy.id, "outcome": outcome}
    note = _norm(args.get("note"))[:1000]
    if note:
        change["note"] = note
    return change, f"conclude:{strategy.id}", _counts(db, plan, strategy.id)


def _dismissal_stands(row: PlanProposal, evidence: dict | None) -> bool:
    """Decision 2: a dismissed proposal stays dismissed, unless a conclude's strategy has had its tasks change."""
    if row.kind != "conclude_strategy":
        return True
    return (row.evidence or {}) == (evidence or {})


# ── the owner's half ─────────────────────────────────────────────────────────────────────────────────────────────

def for_plan(db: Session, plan: MasterPlan) -> dict[str, Any]:
    """The open proposals, with a conclude the rule also asks for marked `on_rule_card` (decision 5)."""
    refresh(db, plan)
    rows = (
        db.query(PlanProposal)
        .filter(PlanProposal.masterplan_id == plan.id, PlanProposal.status == PROPOSAL_OPEN)
        .order_by(PlanProposal.created_at.asc())
        .all()
    )
    ruled = _rule_concludes(db, plan)
    out = []
    for row in rows:
        item = serialize(row)
        item["on_rule_card"] = row.kind == "conclude_strategy" and str(row.change.get("strategy_id")) in ruled
        out.append(item)
    return {"masterplan_id": plan.id, "proposals": out, "max_open": MAX_OPEN}


def _rule_concludes(db: Session, plan: MasterPlan) -> set[str]:
    from apps.masterplan.services.strategy_conclude import propose_strategy_conclusions

    try:
        asked = propose_strategy_conclusions(db, masterplan_id=plan.id, user_id=plan.user_id)
    except Exception:
        return set()
    return {str(e["strategy"]["id"]) for e in asked.get("proposed") or []}


def agent_concludes(db: Session, plan: MasterPlan) -> dict[str, dict]:
    """strategy id → the agent's open conclude proposal on it, for the rule's card (decision 5)."""
    refresh(db, plan)
    rows = db.query(PlanProposal).filter(PlanProposal.masterplan_id == plan.id, PlanProposal.status == PROPOSAL_OPEN,
                                         PlanProposal.kind == "conclude_strategy").all()
    return {str(r.change.get("strategy_id")): {"id": r.id, "why": r.why, "outcome": r.change.get("outcome")}
            for r in rows}


def dismiss(db: Session, plan: MasterPlan, proposal_id: str, note: str | None = None) -> dict[str, Any]:
    row = db.query(PlanProposal).filter(PlanProposal.id == str(proposal_id),
                                        PlanProposal.masterplan_id == plan.id).first()
    if row is None:
        raise ProposalRefused("no such proposal on this plan")
    if row.status != PROPOSAL_OPEN:
        raise ProposalRefused(f"that proposal is already {row.status}")
    row.status, row.decided_at = PROPOSAL_DISMISSED, _now()
    row.note = _norm(note)[:NOTE_MAX] or None
    db.commit()
    return serialize(row)


def dismiss_with_rule(db: Session, plan: MasterPlan, strategy_id: str) -> None:
    """The rule's card was answered "not done": the agent's conclude on the same strategy shared that card."""
    rows = db.query(PlanProposal).filter(PlanProposal.masterplan_id == plan.id, PlanProposal.status == PROPOSAL_OPEN,
                                         PlanProposal.proposal_key == f"conclude:{strategy_id}").all()
    for row in rows:
        row.status, row.decided_at = PROPOSAL_DISMISSED, _now()
        row.note = "not done (answered on the rule's card)"
    if rows:
        db.commit()


def acceptable(db: Session, plan: MasterPlan, proposal_ids: list[str]) -> list[PlanProposal]:
    """The proposals a review accepts: each must be open on this plan."""
    from apps.masterplan.services.plan_refine import RefineRefused

    refresh(db, plan)
    ids = [str(i) for i in proposal_ids or []]
    rows = db.query(PlanProposal).filter(PlanProposal.id.in_(ids), PlanProposal.masterplan_id == plan.id).all()
    found = {r.id: r for r in rows}
    for pid in ids:
        row = found.get(pid)
        if row is None:
            raise RefineRefused(f"proposal {pid} is not on this plan")
        if row.status != PROPOSAL_OPEN:
            raise RefineRefused(f"that proposal is already {row.status}")
    return [found[i] for i in ids]


def mark_accepted(db: Session, rows: list[PlanProposal], *, refinement_id: str | None) -> None:
    moment = _now()
    for row in rows:
        row.status, row.decided_at, row.refinement_id = PROPOSAL_ACCEPTED, moment, refinement_id
    db.commit()


def waiting(db: Session, user_id: Any) -> dict[str, Any]:
    """How many proposals wait on the active plan: the Collaborator's count (`AGENT_DOMAIN_ACCESS_SPEC` decision 6)."""
    plan = _active_plan(db, user_id)
    if plan is None:
        return {"masterplan_id": None, "waiting": 0}
    refresh(db, plan)
    count = db.query(PlanProposal).filter(PlanProposal.masterplan_id == plan.id,
                                          PlanProposal.status == PROPOSAL_OPEN).count()
    return {"masterplan_id": plan.id, "waiting": count}


def for_planner(db: Session, plan: MasterPlan) -> dict[str, list[dict]]:
    """What the agent is shown of its own proposals: the open ones, and those dismissed in the last 90 days with the
    owner's note, so it does not repeat itself."""
    rows = (
        db.query(PlanProposal)
        .filter(PlanProposal.masterplan_id == plan.id,
                PlanProposal.status.in_((PROPOSAL_OPEN, PROPOSAL_DISMISSED)))
        .order_by(PlanProposal.created_at.desc())
        .limit(20)
        .all()
    )
    since = _now() - timedelta(days=DISMISSED_SHOWN_DAYS)

    def line(row: PlanProposal) -> dict:
        change = row.change or {}
        return {"kind": row.kind, "name": change.get("name"), "strategy_id": change.get("strategy_id"),
                "outcome": change.get("outcome"), "note": row.note}

    def recent(row: PlanProposal) -> bool:
        at = row.decided_at
        if at is not None and at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        return at is None or at >= since

    return {
        "open": [line(r) for r in rows if r.status == PROPOSAL_OPEN],
        "dismissed": [line(r) for r in rows if r.status == PROPOSAL_DISMISSED and recent(r)][:5],
    }
