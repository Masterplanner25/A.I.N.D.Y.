"""The review: several changes to the plan, staged together, confirmed with one reason (`MASTERPLAN_REFINE_VS_REVISE_SPEC`
§7.2, step (b) of the build order taken 2026-12-20).

The person looks at the plan whole (the plan map), stages changes, writes why, and confirms. Nothing applies before
that. Every change is checked against the plan first, so a change naming a strategy, objective, phase or task that is
not on this plan refuses the whole review before anything moves. Then the changes apply in order and one refinement
records them all under the one reason.

The services each change calls commit as they go, so a change that fails while applying (a state the checks could not
foresee) stops the review there. What applied stays applied and is recorded, with the failure as evidence; the person
is told which change stopped it. That is the honest outcome: those changes happened.

Only what changes HOW the plan is pursued is here. An objective, the vision, success, the horizon and the posture are
WHAT it aims at: a revise, in Genesis (§7.3).
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy.orm import Session

from AINDY.kernel.syscall_dispatcher import SyscallContext, get_dispatcher
from apps.masterplan.plan_refinements import TRIGGERS
from apps.masterplan.services import strategy_layer_service as layer
from apps.masterplan.services.phase_advance import _dispatch_tasks, _tasks_for
from apps.masterplan.services.plan_refinements import change, clean_reason, record
from apps.masterplan.strategy_layer import PlanObjective, PlanPhase, PlanStrategy

logger = logging.getLogger(__name__)

MAX_CHANGES = 50
NAME_MAX = 300

# op → the fields it needs beyond "op".
OPS = {
    "add_strategy": ("name",),
    "start": ("strategy_id",),
    "conclude": ("strategy_id", "outcome"),
    "abandon": ("strategy_id",),
    "displace": ("strategy_id",),
    "set_objective": ("strategy_id",),
    "move": ("strategy_id",),
    "rename_strategy": ("strategy_id",),
    "add_task": ("strategy_id", "name"),
    "remove_task": ("task_id",),
    "attach_tasks": ("strategy_id", "task_ids"),
    # A phase-advance or pace proposal opens the review with its change staged (§7.11, decision 6): the phase closes,
    # or the target date moves, in the same confirmation as whatever else the owner changes with it.
    "close_phase": ("phase_id",),
    "retarget": (),
}
MAX_NEW_TASKS = 10
FINISHED = {"concluded", "abandoned", "displaced"}


class RefineRefused(ValueError):
    """The review was refused before anything applied."""


def _named(row) -> dict | None:
    return {"id": str(row.id), "name": row.name} if row is not None else None


class _Plan:
    """What the checks need about one plan, read once."""

    def __init__(self, db: Session, plan, user_id: Any):
        self.id = int(plan.id)
        self.objectives = {o.id: o for o in db.query(PlanObjective).filter(PlanObjective.masterplan_id == self.id)}
        self.phases = {p.id: p for p in db.query(PlanPhase).filter(PlanPhase.masterplan_id == self.id)}
        self.strategies = {s.id: s for s in db.query(PlanStrategy).filter(PlanStrategy.masterplan_id == self.id)}
        self.tasks = {int(t["id"]): t for t in _tasks_for(db, masterplan_id=self.id, user_id=user_id)
                      if t.get("id") is not None}
        self.reviews: dict[str, Any] = {}  # what a phase close hands the record as evidence
        # A review accepting the agent's proposals carries the agent's task estimates (SELF_TRUST_CALIBRATION_SPEC §5.5)
        self.estimate_source: str | None = None


def _check(plan: _Plan, index: int, op: dict) -> None:
    def refuse(message: str):
        raise RefineRefused(f"change {index + 1} ({op.get('op')}): {message}")

    kind = op.get("op")
    if kind not in OPS:
        refuse(f"unknown change; one of {sorted(OPS)}")
    for field in OPS[kind]:
        if op.get(field) in (None, "", []):
            refuse(f"needs {field}")
    sid = op.get("strategy_id")
    if sid is not None and str(sid) not in plan.strategies:
        refuse("that strategy is not on this plan")
    if op.get("objective_id") and str(op["objective_id"]) not in plan.objectives:
        refuse("that objective is not on this plan")
    if op.get("phase_id") and str(op["phase_id"]) not in plan.phases:
        refuse("that phase is not on this plan")
    if "name" in OPS[kind] and not " ".join(str(op.get("name") or "").split()):
        refuse("needs a name")
    if kind == "rename_strategy" and not (op.get("name") or op.get("description") is not None):
        refuse("needs a new name or description")
    if kind == "remove_task":
        task = plan.tasks.get(int(op["task_id"])) if str(op["task_id"]).isdigit() else None
        if task is None:
            refuse("that task is not on this plan")
        if task.get("status") == "completed":
            refuse("a completed task stays: it is the record of work done")
    if kind == "attach_tasks":
        missing = [t for t in op["task_ids"] if not str(t).isdigit() or int(t) not in plan.tasks]
        if missing:
            refuse(f"tasks not on this plan: {missing}")
    if kind == "add_task" and plan.strategies[str(sid)].status in FINISHED:
        refuse("that strategy is finished; tasks go on a strategy being pursued")
    if kind == "add_strategy" and op.get("tasks") is not None:
        tasks = op["tasks"]
        if not isinstance(tasks, list) or len(tasks) > MAX_NEW_TASKS:
            refuse(f"tasks is a list of at most {MAX_NEW_TASKS}")
        if any(not " ".join(str((t.get("name") if isinstance(t, dict) else t) or "").split()) for t in tasks):
            refuse("every task needs a name")


def _task_call(db: Session, name: str, payload: dict, user_id: Any, capability: str) -> dict:
    """A task syscall that must succeed: unlike `_dispatch_tasks`, a refusal raises, so the review says so."""
    ctx = SyscallContext(
        execution_unit_id=str(uuid.uuid4()), user_id=str(user_id), capabilities=[capability],
        trace_id="", metadata={"_db": db},
    )
    result = get_dispatcher().dispatch(name, payload, ctx)
    if result.get("status") != "success":
        raise ValueError(f"{name} refused: {result.get('error')}")
    return result.get("data") or {}


def _create_task(db: Session, plan_id: int, strategy: PlanStrategy, op: dict, user_id: Any,
                 estimate_source: str | None = None) -> dict:
    payload = {"name": " ".join(str(op["name"]).split())[:NAME_MAX], "masterplan_id": plan_id,
               "strategy_id": strategy.id, "phase_id": strategy.phase_id}
    if op.get("estimated_hours") not in (None, ""):
        payload["estimated_hours"] = float(op["estimated_hours"])
        if estimate_source:
            payload["estimate_source"] = estimate_source
    return _task_call(db, "sys.v1.task.create", payload, user_id, "task.create")


def _apply(db: Session, plan: _Plan, op: dict, user_id: Any) -> dict | list[dict] | None:
    """One change. Returns its record (a list when it made several), or None when it changed nothing."""
    kind = op["op"]
    sid = str(op["strategy_id"]) if op.get("strategy_id") else None
    row = plan.strategies.get(sid) if sid else None

    if kind == "add_strategy":
        created = layer.create_strategy(
            db, user_id=user_id, masterplan_id=plan.id, name=op["name"], objective_id=op.get("objective_id"),
            phase_id=op.get("phase_id"), description=op.get("description"), origin=op.get("origin") or "planned",
        )
        row = db.query(PlanStrategy).filter(PlanStrategy.id == created["id"]).first()
        plan.strategies[created["id"]] = row
        made = [change("strategy_added", created["id"], created["name"], None, {
            "origin": created["origin"], "status": created["status"],
            "objective": _named(plan.objectives.get(created.get("objective_id"))),
            "phase": _named(plan.phases.get(created.get("phase_id"))),
        })]
        for task in op.get("tasks") or []:
            spec = task if isinstance(task, dict) else {"name": task}
            done = _create_task(db, plan.id, row, spec, user_id, plan.estimate_source)
            made.append(change("task_added", done.get("task_id"), done.get("task_name"), None,
                               {"strategy": _named(row), "estimated_hours": spec.get("estimated_hours")}))
        return made

    if kind in ("start", "conclude", "abandon", "displace"):
        before = row.status
        if kind == "start":
            result = layer.start_strategy(db, strategy_id=sid)
        elif kind == "conclude":
            result = layer.conclude_strategy(db, strategy_id=sid, outcome=op["outcome"], note=op.get("note"))
        elif kind == "abandon":
            result = layer.abandon_strategy(db, strategy_id=sid, note=op.get("note"), outcome=op.get("outcome"))
        else:
            result = layer.displace_strategy(db, strategy_id=sid, note=op.get("note"))
        if not result or result.get("status") == before:
            return None
        past = {"start": "started", "conclude": "concluded", "abandon": "abandoned", "displace": "displaced"}[kind]
        return change(f"strategy_{past}", sid, result["name"], before, result["status"])

    if kind == "set_objective":
        before = row.objective_id
        to = op.get("objective_id") or None
        if (before or None) == to:
            return None
        layer.set_strategy_objective(db, strategy_id=sid, objective_id=to)
        return change("strategy_objective_changed", sid, row.name,
                      _named(plan.objectives.get(before)), _named(plan.objectives.get(to)))

    if kind == "move":
        before = row.phase_id
        to = op.get("phase_id") or None
        if (before or None) == to:
            return None
        layer.move_strategy_to_phase(db, strategy_id=sid, phase_id=to)
        ids = [i for i, t in plan.tasks.items() if str(t.get("strategy_id") or "") == sid]
        if to and ids:
            _dispatch_tasks(db, "sys.v1.task.set_phase",
                            {"masterplan_id": plan.id, "phase_id": to, "task_ids": ids}, user_id=user_id)
        return change("strategy_phase_changed", sid, row.name,
                      _named(plan.phases.get(before)), _named(plan.phases.get(to)))

    if kind == "rename_strategy":
        before = {"name": row.name, "description": row.description or ""}
        name = " ".join(str(op.get("name") or "").split())[:NAME_MAX] or row.name
        description = row.description if op.get("description") is None else (str(op["description"]).strip() or None)
        if name == row.name and (description or "") == (row.description or ""):
            return None
        row.name, row.description = name, description
        db.commit()
        return change("strategy_renamed", sid, name, before, {"name": name, "description": description or ""})

    if kind == "add_task":
        created = _create_task(db, plan.id, row, op, user_id, plan.estimate_source)
        return change("task_added", created.get("task_id"), created.get("task_name"), None,
                      {"strategy": _named(row), "estimated_hours": op.get("estimated_hours")})

    if kind == "remove_task":
        task_id = int(op["task_id"])
        task = plan.tasks[task_id]
        deleted = _task_call(db, "sys.v1.task.delete_by_ids", {"task_ids": [task_id], "user_id": str(user_id)},
                             user_id, "task.write")
        if not int(deleted.get("deleted_count") or 0):
            raise ValueError("the task could not be removed")
        db.commit()   # the delete only flushes
        plan.tasks.pop(task_id, None)
        home = plan.strategies.get(str(task.get("strategy_id") or ""))
        return change("task_removed", task_id, task.get("name"), {"strategy": _named(home), "status": task.get("status")},
                      None)

    if kind == "attach_tasks":
        ids = [int(t) for t in op["task_ids"]]
        moving = [i for i in ids if str(plan.tasks[i].get("strategy_id") or "") != sid]
        if not moving:
            return None
        _dispatch_tasks(db, "sys.v1.task.set_strategy",
                        {"masterplan_id": plan.id, "strategy_id": sid, "phase_id": row.phase_id, "task_ids": moving},
                        user_id=user_id)
        return change("tasks_attached", sid, row.name, None,
                      {"task_ids": moving, "tasks": [plan.tasks[i].get("name") for i in moving]})

    if kind == "close_phase":
        from apps.masterplan.services.phase_advance import confirm_phase_advance

        result = confirm_phase_advance(db, masterplan_id=plan.id, phase_id=str(op["phase_id"]), user_id=user_id)
        plan.reviews["phase_advance"] = result.get("review")
        completed, activated = result.get("completed") or {}, result.get("activated") or {}
        made = [change("phase_closed", completed.get("id") or op["phase_id"], completed.get("name"), "active",
                       "completed")]
        if activated.get("id"):
            made.append(change("phase_opened", activated["id"], activated.get("name"), "pending", "active"))
        return made

    if kind == "retarget":
        from apps.masterplan.services.pace import DECISION_RETARGET, confirm_pace_review

        result = confirm_pace_review(db, masterplan_id=plan.id, user_id=user_id, decision=DECISION_RETARGET)
        return change("target_date_moved", plan.id, "target date", result.get("target_date_from"),
                      result.get("target_date_to"))

    raise RefineRefused(f"unknown change {kind}")  # unreachable: _check refuses it first


def refine(
    db: Session,
    plan,
    user_id: Any,
    *,
    reason: str,
    changes: list[dict],
    trigger: str = "owner",
    evidence: dict | None = None,
    proposal_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Check every change, apply them in order, record one refinement. Raises RefineRefused before anything applies.

    `proposal_ids` names the agent's proposals this review accepts (§7.11): they must be open on this plan, the
    refinement's trigger is then `agent`, and once it is recorded they are marked accepted and point at it."""
    from apps.masterplan.services import plan_proposals

    why = clean_reason(reason)
    if not why:
        raise RefineRefused("a review needs a reason: say why the plan is changing")
    if trigger not in TRIGGERS or (trigger == "agent" and not proposal_ids):
        raise RefineRefused(f"trigger must be one of {[t for t in TRIGGERS if t != 'agent']}")
    accepting = plan_proposals.acceptable(db, plan, proposal_ids) if proposal_ids else []
    if accepting:
        trigger = "agent"
    if not changes:
        raise RefineRefused("nothing to change")
    if len(changes) > MAX_CHANGES:
        raise RefineRefused(f"at most {MAX_CHANGES} changes in one review")

    state = _Plan(db, plan, user_id)
    if accepting:
        state.estimate_source = "agent"
    for index, op in enumerate(changes):
        if not isinstance(op, dict):
            raise RefineRefused(f"change {index + 1}: not a change")
        _check(state, index, op)

    applied: list[dict] = []
    failed = None
    for index, op in enumerate(changes):
        try:
            done = _apply(db, state, op, user_id)
        except Exception as exc:  # a state the checks could not foresee; what applied stays applied
            db.rollback()
            logger.warning("plan_refine_change_failed plan=%s index=%s op=%s", state.id, index, op.get("op"),
                           exc_info=True)
            failed = {"index": index, "op": op.get("op"), "message": str(exc)}
            break
        if done is not None:
            applied.extend(done if isinstance(done, list) else [done])

    proof = dict(evidence or {})
    proof.update({k: v for k, v in state.reviews.items() if v})
    if accepting:
        proof["proposals"] = [{"id": p.id, "kind": p.kind, "why": p.why} for p in accepting]
    if failed:
        proof["stopped_at"] = failed
    refinement = record(db, masterplan_id=state.id, user_id=user_id, changes=applied, trigger=trigger,
                        reason=why, evidence=proof or None) if applied else None
    if accepting and applied:
        plan_proposals.mark_accepted(db, accepting, refinement_id=(refinement or {}).get("id"))
    return {"refinement": refinement, "applied": len(applied), "failed": failed}
