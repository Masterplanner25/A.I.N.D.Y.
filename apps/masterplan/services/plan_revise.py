"""Revise: a new version of the plan that keeps what still holds (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3).

A refine changes HOW, in place (`plan_refine.py`). A revise changes WHAT the plan aims at, so it makes a new version,
and it happens in Genesis (decision 5): "Revise this plan" opens a Genesis session seeded from the current plan, and
locking that session makes `V{n+1}`. What is new here is the lock: it no longer starts from scratch.

- An objective the new draft keeps is seeded as usual and names the one it came from (`carried_from_id`). A kept
  objective is matched by name, or by the owner's choice when the conversation renamed it.
- **Live links follow the copy:** goal → objective and work → objective links move to the kept objective; active and
  proposed strategies move to the new version under their kept objective, with their open tasks; a plan's open tasks
  that belong to no strategy move too, because they are live work.
- **History stays where it happened:** finished strategies, completed tasks, closed phases and a retired objective
  remain on the old version, which is the record of what was tried.
- A live strategy whose objective the new version drops is never moved silently (decision 4): the lock asks the owner
  to re-home it under a kept or new objective, or to set it aside. Until every one is answered the lock refuses, and
  nothing is locked.
- Worth declarations are carried into the session with their verification, so the conversation shows them and the
  lock records them for the new version (decision 7).
- Locking a revise activates the new version at once. In between, the old version would be active with its live work
  already moved.

One revise record on each version (`plan_refinements`, kind `revise`): the old one names the new, the new names the
old, and both say what was kept, added, retired, moved and set aside.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from AINDY.kernel.syscall_dispatcher import SyscallContext, get_dispatcher
from AINDY.platform_layer.user_ids import parse_user_id
from apps.masterplan.goals import GoalObjective
from apps.masterplan.masterplan import GenesisSessionDB, MasterPlan
from apps.masterplan.plan_refinements import KIND_REVISE
from apps.masterplan.services import plan_refinements as refinements
from apps.masterplan.strategy_layer import (
    STRATEGY_ACTIVE,
    STRATEGY_PROPOSED,
    PlanObjective,
    PlanPhase,
    PlanStrategy,
)
from apps.masterplan.work_model import WorkObjective

logger = logging.getLogger(__name__)

LIVE_STATUSES = (STRATEGY_PROPOSED, STRATEGY_ACTIVE)
DISPLACE = "displace"
WORTH_KEY = "declared_worth"


class ReviseRefused(ValueError):
    """The revise cannot go ahead as asked. `detail` carries what the owner needs to answer."""

    def __init__(self, message: str, *, error: str = "revise_refused", detail: dict | None = None):
        super().__init__(message)
        self.error = error
        self.detail = detail or {}


def _key(name: Any) -> str:
    return " ".join(str(name or "").split()).lower()


def _now() -> datetime:
    return datetime.now(timezone.utc)


# ── Opening a revise ────────────────────────────────────────────────────────────────────────────────────────────────


def _opening(plan: MasterPlan, objectives, phases, strategies, worth: list) -> str:
    structure = plan.structure_json if isinstance(plan.structure_json, dict) else {}
    vision = structure.get("vision_statement") or structure.get("vision_summary")
    lines = [f"We are revising your plan, {plan.version_label or 'the current version'}. Here is what it says now."]
    if vision:
        lines.append(f"Vision: {vision}")
    if structure.get("primary_mechanism"):
        lines.append(f"How: {structure['primary_mechanism']}")
    if plan.duration_years:
        lines.append(f"Horizon: {plan.duration_years:g} years.")
    if objectives:
        lines.append("Objectives:")
        for obj in objectives:
            live = [s.name for s in strategies if s.objective_id == obj.id]
            served = f" (being pursued by: {', '.join(live)})" if live else " (no active strategy)"
            lines.append(f"- {obj.name}{served}")
    if phases:
        lines.append("Phases: " + ", ".join(p.name for p in phases) + ".")
    if worth:
        lines.append("What you said things are worth, carried forward:")
        for entry in worth:
            if isinstance(entry, dict) and entry.get("label"):
                lines.append(f"- {entry['label']}: {entry.get('value')}")
    lines.append(
        "What has changed in what you are aiming at? Objectives you keep carry their goals, works, strategies and "
        "open tasks into the new version; one you drop stays on this version as the record."
    )
    return "\n".join(lines)


def start_revise(db: Session, *, plan: MasterPlan, user_id: Any) -> GenesisSessionDB:
    """Open (or return) the Genesis session that revises `plan`.

    Genesis keeps one active session per person. An open session revising this plan is returned as it is. An open
    session with no conversation yet becomes the revise. One with a conversation is refused: it is the owner's work,
    and turning it into something else would lose what it was for.
    """
    uid = parse_user_id(user_id)
    open_session = (
        db.query(GenesisSessionDB)
        .filter(GenesisSessionDB.user_id == uid, GenesisSessionDB.status == "active")
        .order_by(GenesisSessionDB.id.desc())
        .first()
    )
    if open_session is not None:
        if open_session.revises_plan_id == plan.id:
            return open_session
        if open_session.transcript or open_session.draft_json:
            raise ReviseRefused(
                "You have a Genesis conversation open. Lock it, or finish with it, before revising this plan.",
                error="genesis_session_open",
                detail={"session_id": open_session.id},
            )

    objectives = (
        db.query(PlanObjective).filter(PlanObjective.masterplan_id == plan.id).order_by(PlanObjective.ordinal).all()
    )
    phases = db.query(PlanPhase).filter(PlanPhase.masterplan_id == plan.id).order_by(PlanPhase.ordinal).all()
    strategies = (
        db.query(PlanStrategy)
        .filter(PlanStrategy.masterplan_id == plan.id, PlanStrategy.status.in_(LIVE_STATUSES))
        .all()
    )
    structure = plan.structure_json if isinstance(plan.structure_json, dict) else {}

    worth: list = []
    if plan.linked_genesis_session_id:
        origin = db.query(GenesisSessionDB).filter(GenesisSessionDB.id == plan.linked_genesis_session_id).first()
        stated = (origin.summarized_state or {}).get(WORTH_KEY) if origin is not None else None
        # Carried with their `verified` flag: each was checked against the conversation it was said in, which this
        # session does not hold (genesis_worth.supported_declarations honours the flag).
        worth = [dict(e) for e in (stated or []) if isinstance(e, dict) and e.get("verified")]

    state = {
        "vision_summary": structure.get("vision_statement") or structure.get("vision_summary"),
        "time_horizon": plan.duration_years or structure.get("time_horizon_years"),
        "mechanism_summary": structure.get("primary_mechanism"),
        "assets_summary": structure.get("key_assets"),
        "inferred_domains": [o.name for o in objectives],
        "inferred_phases": [p.name for p in phases],
        WORTH_KEY: worth,
        "confidence": 0.5,
    }
    opening = {"role": "assistant", "content": _opening(plan, objectives, phases, strategies, worth),
               "at": _now().isoformat()}

    session = open_session or GenesisSessionDB(user_id=uid, synthesis_ready=False)
    if open_session is None:
        db.add(session)
    session.revises_plan_id = plan.id
    session.summarized_state = state
    session.transcript = [opening]
    db.commit()
    db.refresh(session)
    return session


def session_payload(session: GenesisSessionDB) -> dict[str, Any]:
    return {
        "session_id": session.id,
        "status": session.status,
        "revises_plan_id": session.revises_plan_id,
        "synthesis_ready": bool(session.synthesis_ready),
        "summarized_state": session.summarized_state,
        "transcript": session.transcript or [],
    }


# ── What the lock will do ───────────────────────────────────────────────────────────────────────────────────────────


def _draft_objective_names(draft: Any) -> list[str]:
    domains = (draft or {}).get("core_domains") if isinstance(draft, dict) else None
    names: list[str] = []
    for domain in domains or []:
        name = " ".join(str((domain or {}).get("name") or "").split())[:300] if isinstance(domain, dict) else ""
        if name and _key(name) not in {_key(n) for n in names}:
            names.append(name)
    return names


def preview(db: Session, *, old_plan: MasterPlan, draft: Any) -> dict[str, Any]:
    """What a lock of `draft` would carry from `old_plan`, before any choice the owner makes."""
    new_names = _draft_objective_names(draft)
    by_key = {_key(n): n for n in new_names}
    objectives = (
        db.query(PlanObjective)
        .filter(PlanObjective.masterplan_id == old_plan.id)
        .order_by(PlanObjective.ordinal)
        .all()
    )
    strategies = (
        db.query(PlanStrategy)
        .filter(PlanStrategy.masterplan_id == old_plan.id, PlanStrategy.status.in_(LIVE_STATUSES))
        .all()
    )
    goal_links = _count_links(db, GoalObjective, [o.id for o in objectives])
    work_links = _count_links(db, WorkObjective, [o.id for o in objectives])
    return {
        "revises_plan_id": old_plan.id,
        "revises_version": old_plan.version_label,
        "new_objectives": new_names,
        "objectives": [
            {
                "id": o.id,
                "name": o.name,
                "kept_as": by_key.get(_key(o.name)),
                "goal_links": goal_links.get(o.id, 0),
                "work_links": work_links.get(o.id, 0),
            }
            for o in objectives
        ],
        "strategies": [
            {"id": s.id, "name": s.name, "status": s.status, "objective_id": s.objective_id} for s in strategies
        ],
    }


def _count_links(db: Session, model, objective_ids: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    if not objective_ids:
        return counts
    for row in db.query(model.objective_id).filter(model.objective_id.in_(objective_ids)).all():
        counts[row[0]] = counts.get(row[0], 0) + 1
    return counts


def resolve(db: Session, *, old_plan: MasterPlan, draft: Any, choices: dict | None) -> dict[str, Any]:
    """Check the owner's choices against the draft, and say exactly what the lock will do. Raises ReviseRefused.

    `choices`: `{"objectives": {old_objective_id: new_name | null}, "strategies": {strategy_id: new_name | "displace"},
    "reason": "..."}`. An objective left out keeps its name match; null retires it. A live strategy under a retired
    objective must be answered; one under a kept objective follows it unless answered otherwise.
    """
    choices = choices if isinstance(choices, dict) else {}
    base = preview(db, old_plan=old_plan, draft=draft)
    new_by_key = {_key(n): n for n in base["new_objectives"]}
    old_ids = {o["id"] for o in base["objectives"]}

    def new_name(value: Any, what: str) -> str:
        name = new_by_key.get(_key(value))
        if name is None:
            raise ReviseRefused(f"{what}: '{value}' is not an objective of the new version.", detail=base)
        return name

    keep: dict[str, str | None] = {o["id"]: o["kept_as"] for o in base["objectives"]}
    for old_id, value in (choices.get("objectives") or {}).items():
        if old_id not in old_ids:
            raise ReviseRefused("An objective chosen is not on the plan being revised.", detail=base)
        keep[old_id] = None if value in (None, "") else new_name(value, "Keeping an objective")
    taken: dict[str, str] = {}
    for old_id, name in keep.items():
        if name is None:
            continue
        if _key(name) in taken:
            raise ReviseRefused(
                f"Two objectives cannot both be kept as '{name}'. Keep one, and retire or rename the other.",
                detail=base,
            )
        taken[_key(name)] = old_id

    strategy_choices = choices.get("strategies") or {}
    live_ids = {s["id"] for s in base["strategies"]}
    for sid in strategy_choices:
        if sid not in live_ids:
            raise ReviseRefused("A strategy chosen is not a live strategy of the plan being revised.", detail=base)

    moves: list[dict] = []
    unanswered: list[dict] = []
    for s in base["strategies"]:
        answer = strategy_choices.get(s["id"])
        if answer == DISPLACE:
            moves.append({"strategy": s, "to": DISPLACE})
            continue
        if answer not in (None, ""):
            moves.append({"strategy": s, "to": new_name(answer, f"Re-homing '{s['name']}'")})
            continue
        if s["objective_id"] is None:
            moves.append({"strategy": s, "to": None})  # served no objective before, and still serves none
        elif keep.get(s["objective_id"]):
            moves.append({"strategy": s, "to": keep[s["objective_id"]]})
        else:
            unanswered.append(s)
    if unanswered:
        raise ReviseRefused(
            "Some strategies serve an objective this version drops. Re-home each one or set it aside.",
            error="revise_needs_decisions",
            detail=base | {"unanswered": unanswered},
        )
    return {
        "preview": base,
        "keep": keep,
        "moves": moves,
        "reason": refinements.clean_reason(choices.get("reason")),
    }


# ── The carry ───────────────────────────────────────────────────────────────────────────────────────────────────────


def _task_call(db: Session, name: str, payload: dict, *, user_id: Any) -> dict:
    ctx = SyscallContext(
        execution_unit_id=str(uuid.uuid4()),
        user_id=str(user_id),
        capabilities=["task.read", "task.update"],
        trace_id="",
        metadata={"_db": db},
    )
    result = get_dispatcher().dispatch(name, payload, ctx)
    if result.get("status") != "success":
        raise RuntimeError(f"{name} refused: {result.get('error')}")
    return result.get("data") or {}


def carry_forward(
    db: Session, *, old_plan: MasterPlan, new_plan: MasterPlan, plan: dict[str, Any], user_id: Any
) -> dict[str, Any]:
    """Apply a resolved revise to a freshly locked `new_plan`, activate it, and record it on both versions.

    Everything but the set-asides lands in one commit: the objectives' lineage, the links, the strategies and the
    open tasks. A set-aside goes through the same move the plan page uses, which records its own release of tasks.
    """
    from apps.masterplan.services import strategy_layer_service as layer

    new_objectives = {
        _key(o.name): o for o in db.query(PlanObjective).filter(PlanObjective.masterplan_id == new_plan.id).all()
    }
    old_phases = db.query(PlanPhase).filter(PlanPhase.masterplan_id == old_plan.id).all()
    new_phases = {_key(p.name): p.id for p in db.query(PlanPhase).filter(PlanPhase.masterplan_id == new_plan.id)}
    phase_map = {p.id: new_phases.get(_key(p.name)) for p in old_phases}
    old_names = {o["id"]: o["name"] for o in plan["preview"]["objectives"]}

    changes: list[dict] = []

    for move in plan["moves"]:
        if move["to"] == DISPLACE:
            layer.displace_strategy(db, strategy_id=move["strategy"]["id"], note="set aside in a revise")
            changes.append(refinements.change("strategy_displaced", move["strategy"]["id"], move["strategy"]["name"],
                                              move["strategy"]["status"], "displaced"))

    kept_ids: dict[str, str] = {}
    for old_id, name in plan["keep"].items():
        if not name:
            changes.append(refinements.change("objective_retired", old_id, old_names.get(old_id), old_names.get(old_id),
                                              None))
            continue
        target = new_objectives.get(_key(name))
        if target is None:  # the seed skipped it; nothing to carry onto
            continue
        target.carried_from_id = old_id
        kept_ids[old_id] = target.id
        before = old_names.get(old_id)
        changes.append(refinements.change("objective_kept", target.id, name, before, name))
    carried_targets = set(kept_ids.values())
    for key, obj in new_objectives.items():
        if obj.id not in carried_targets:
            changes.append(refinements.change("objective_added", obj.id, obj.name, None, obj.name))

    goal_links = work_links = 0
    for old_id, new_id in kept_ids.items():
        goal_links += (
            db.query(GoalObjective).filter(GoalObjective.objective_id == old_id)
            .update({"objective_id": new_id}, synchronize_session=False)
        )
        work_links += (
            db.query(WorkObjective).filter(WorkObjective.objective_id == old_id)
            .update({"objective_id": new_id}, synchronize_session=False)
        )

    moved_strategy_ids: list[str] = []
    for move in plan["moves"]:
        if move["to"] == DISPLACE:
            continue
        row = db.query(PlanStrategy).filter(PlanStrategy.id == move["strategy"]["id"]).first()
        if row is None:
            continue
        target = new_objectives.get(_key(move["to"])) if move["to"] else None
        row.masterplan_id = new_plan.id
        row.objective_id = target.id if target is not None else None
        row.phase_id = phase_map.get(row.phase_id) if row.phase_id else None
        moved_strategy_ids.append(row.id)
        changes.append(refinements.change("strategy_carried", row.id, row.name, None,
                                          {"objective": move["to"]}))

    tasks = _task_call(db, "sys.v1.task.list_for_masterplan", {"masterplan_id": old_plan.id}, user_id=user_id)
    open_ids = [
        t["id"] for t in (tasks.get("tasks") or [])
        if t.get("status") != "completed"
        and (t.get("strategy_id") is None or t.get("strategy_id") in moved_strategy_ids)
    ]
    moved = _task_call(
        db, "sys.v1.task.move_to_plan",
        {"from_masterplan_id": old_plan.id, "to_masterplan_id": new_plan.id, "task_ids": open_ids,
         "phase_map": {k: v for k, v in phase_map.items()}},
        user_id=user_id,
    )

    # Activate: the new version is the plan from now on (`genesis_service.activate_masterplan_genesis` does the same).
    uid = parse_user_id(user_id)
    db.query(MasterPlan).filter(MasterPlan.user_id == uid).update({"is_active": False}, synchronize_session=False)
    new_plan.is_active = True
    new_plan.status = "active"
    new_plan.activated_at = _now().replace(tzinfo=None)
    db.commit()

    summary = {
        "revised_from": old_plan.id,
        "version": new_plan.version_label,
        "objectives_kept": len(kept_ids),
        "objectives_retired": sum(1 for v in plan["keep"].values() if not v),
        "goal_links_moved": int(goal_links or 0),
        "work_links_moved": int(work_links or 0),
        "strategies_carried": len(moved_strategy_ids),
        "strategies_set_aside": sum(1 for m in plan["moves"] if m["to"] == DISPLACE),
        "tasks_moved": int(moved.get("moved") or 0),
    }
    reason = plan.get("reason") or f"Revised in Genesis into {new_plan.version_label}."
    refinements.record(db, masterplan_id=old_plan.id, user_id=user_id, kind=KIND_REVISE, reason=reason,
                       changes=changes, evidence=summary | {"new_plan_id": new_plan.id})
    refinements.record(db, masterplan_id=new_plan.id, user_id=user_id, kind=KIND_REVISE, reason=reason,
                       changes=changes, evidence=summary)
    return summary
