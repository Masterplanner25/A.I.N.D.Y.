"""Task domain syscall handlers."""
from __future__ import annotations

import logging
from datetime import datetime, timezone

from AINDY.kernel.syscall_registry import SyscallContext, register_syscall
from AINDY.platform_layer.user_ids import require_user_id

logger = logging.getLogger(__name__)


def _serialize_task(task) -> dict:
    return {
        "id": str(task.id) if getattr(task, "id", None) is not None else None,
        "name": getattr(task, "name", None),
        "status": getattr(task, "status", None),
        "priority": getattr(task, "priority", None),
        "masterplan_id": getattr(task, "masterplan_id", None),
        "automation_type": getattr(task, "automation_type", None),
        "automation_config": getattr(task, "automation_config", None),
        "end_time": (
            task.end_time.isoformat()
            if getattr(task, "end_time", None) is not None
            else None
        ),
    }


def _task_name(payload: dict, syscall_name: str) -> str:
    name = payload.get("task_name") or payload.get("name")
    if not name:
        raise ValueError(f"{syscall_name} requires 'task_name' or 'name'")
    return name


def _session_from_context(ctx: SyscallContext):
    from AINDY.db.database import SessionLocal

    external_db = ctx.metadata.get("_db")
    if external_db is not None:
        return external_db, False
    return SessionLocal(), True


def _context_user_id(ctx: SyscallContext):
    user_id = require_user_id(ctx.user_id)
    logger.debug("[task_syscall] using user_id=%s", user_id)
    return user_id


def _handle_task_delete_many(payload: dict, ctx: SyscallContext) -> dict:
    """Delete the named tasks within one masterplan.

    Takes explicit ids and a plan scope. Which rows are safe to delete is a masterplan
    judgement — `retire_phase_as_task_rows` refuses completed rows and rows with outside
    dependents before it ever gets here — and tasks owns the write.

    ★ Re-checks `status != completed` anyway. The caller's refusal is the real guard, but a
    delete is irreversible and this is the last place that can say no: a completed task is
    work someone did, and WCU accrues from completed tasks.
    """
    from apps.tasks.models import Task

    masterplan_id = payload.get("masterplan_id")
    task_ids = payload.get("task_ids") or []
    if masterplan_id is None:
        raise ValueError("sys.v1.task.delete_many requires 'masterplan_id'")
    if not task_ids:
        return {"deleted": 0, "refused_completed": 0}

    db, owns_session = _session_from_context(ctx)
    try:
        rows = (
            db.query(Task)
            .filter(
                Task.masterplan_id == int(masterplan_id),
                Task.id.in_([int(i) for i in task_ids]),
            )
            .all()
        )
        deletable = [r for r in rows if r.status != "completed"]
        refused = len(rows) - len(deletable)
        for row in deletable:
            db.delete(row)
        db.commit()
        return {"deleted": len(deletable), "refused_completed": refused}
    finally:
        if owns_session:
            db.close()


def _handle_task_set_phase(payload: dict, ctx: SyscallContext) -> dict:
    """Attach the named tasks to a plan phase.

    Takes explicit task ids rather than deriving them. Which tasks belong in a phase is a
    masterplan judgement — notably, that a task whose NAME matches a phase is a phase wearing a
    task row and must not be attached to the layer replacing it (STRATEGY_LAYER_SPEC §8). Tasks
    owns the write; masterplan owns the decision.

    Scoped to one masterplan so a stray id cannot reach across plans.
    """
    from apps.tasks.models import Task

    masterplan_id = payload.get("masterplan_id")
    phase_id = payload.get("phase_id")
    task_ids = payload.get("task_ids") or []
    if masterplan_id is None or not phase_id:
        raise ValueError(
            "sys.v1.task.set_phase requires 'masterplan_id' and 'phase_id'"
        )
    if not task_ids:
        return {"attached": 0}

    db, owns_session = _session_from_context(ctx)
    try:
        rows = (
            db.query(Task)
            .filter(
                Task.masterplan_id == int(masterplan_id),
                Task.id.in_([int(i) for i in task_ids]),
            )
            .all()
        )
        for task in rows:
            task.phase_id = str(phase_id)
        db.commit()
        return {"attached": len(rows), "requested": len(task_ids)}
    finally:
        if owns_session:
            db.close()


def _handle_task_set_strategy(payload: dict, ctx: SyscallContext) -> dict:
    """Attach the named tasks to a strategy, and to the strategy's phase.

    The mirror of `set_phase` one tier down, with the same split: tasks owns the write,
    masterplan owns the decision (which strategy, and that it is on this plan). A task
    under a strategy is scheduled where the strategy is, so `phase_id` comes along — the
    caller passes it rather than this handler looking it up, because tasks does not read
    `plan_strategies`.

    Completed tasks are attached too: attributing work already done to the approach it was
    done under is the point (STRATEGY_LAYER_SPEC §5b).
    """
    from apps.tasks.models import Task

    masterplan_id = payload.get("masterplan_id")
    strategy_id = payload.get("strategy_id")
    phase_id = payload.get("phase_id")
    task_ids = payload.get("task_ids") or []
    if masterplan_id is None or not strategy_id:
        raise ValueError("sys.v1.task.set_strategy requires 'masterplan_id' and 'strategy_id'")
    if not task_ids:
        return {"attached": 0}

    db, owns_session = _session_from_context(ctx)
    try:
        rows = (
            db.query(Task)
            .filter(
                Task.masterplan_id == int(masterplan_id),
                Task.id.in_([int(i) for i in task_ids]),
            )
            .all()
        )
        for task in rows:
            task.strategy_id = str(strategy_id)
            if phase_id:
                task.phase_id = str(phase_id)
        db.commit()
        return {"attached": len(rows), "requested": len(task_ids)}
    finally:
        if owns_session:
            db.close()


def _handle_task_release_from_strategy(payload: dict, ctx: SyscallContext) -> dict:
    """Detach INCOMPLETE tasks from a strategy; leave completed ones exactly as they are.

    ★ The asymmetry is the point (`STRATEGY_LAYER_SPEC` §6 Q4). Abandoning an approach must
    not destroy the record of work actually done, and WCU accrues from completed tasks — so
    unlinking or cancelling them would retroactively reduce the work you did, which is false.
    You did the work; the approach is what failed.

    Owned by tasks rather than by masterplan because `tasks` is a core-domain table and
    masterplan reaches it through syscalls, never by import
    (`test_masterplan_bootstrap_keeps_only_identity_as_direct_app_dependency`).
    """
    from apps.tasks.models import Task

    strategy_id = payload.get("strategy_id")
    if not strategy_id:
        raise ValueError("sys.v1.task.release_from_strategy requires 'strategy_id'")

    db, owns_session = _session_from_context(ctx)
    try:
        rows = (
            db.query(Task)
            .filter(Task.strategy_id == str(strategy_id), Task.status != "completed")
            .all()
        )
        for task in rows:
            task.strategy_id = None
        kept = (
            db.query(Task)
            .filter(Task.strategy_id == str(strategy_id), Task.status == "completed")
            .count()
        )
        db.commit()
        # Both numbers are returned, because "3 released" alone does not say whether anything
        # was preserved, and preserving is the half that matters.
        return {"released": len(rows), "completed_kept": kept}
    finally:
        if owns_session:
            db.close()


def _handle_task_move_to_plan(payload: dict, ctx: SyscallContext) -> dict:
    """Move the named OPEN tasks of one plan to another version of it (a revise, MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3).

    Completed tasks never move: they stay on the version they were done under, which is the record of what was done.
    Masterplan decides which tasks and which phase each lands in; tasks writes. `phase_map` maps an old phase id to its
    counterpart on the new version, and a phase with no counterpart leaves the task unscheduled. A task keeps its
    strategy: the strategy row moves with it. Scoped to the caller and to the source plan, so a stray id moves
    nothing. Flushes and leaves the commit to the caller, so a revise lands whole or not at all.
    """
    from apps.tasks.models import Task

    from_id = payload.get("from_masterplan_id")
    to_id = payload.get("to_masterplan_id")
    task_ids = payload.get("task_ids") or []
    phase_map = payload.get("phase_map") or {}
    if from_id is None or to_id is None:
        raise ValueError("sys.v1.task.move_to_plan requires 'from_masterplan_id' and 'to_masterplan_id'")
    if not task_ids:
        return {"moved": 0, "refused_completed": 0}
    user_id = _context_user_id(ctx)

    db, owns_session = _session_from_context(ctx)
    try:
        rows = (
            db.query(Task)
            .filter(
                Task.masterplan_id == int(from_id),
                Task.user_id == user_id,
                Task.id.in_([int(i) for i in task_ids]),
            )
            .all()
        )
        moved = refused = 0
        for task in rows:
            if task.status == "completed":
                refused += 1
                continue
            task.masterplan_id = int(to_id)
            if task.phase_id:
                task.phase_id = phase_map.get(str(task.phase_id))
            moved += 1
        db.flush()
        return {"moved": moved, "refused_completed": refused}
    finally:
        if owns_session:
            db.commit()
            db.close()


def _handle_task_create(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.task_service import create_task

    name = _task_name(payload, "sys.v1.task.create")
    user_id = _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        task = create_task(
            db=db,
            name=name,
            category=payload.get("category"),
            priority=payload.get("priority"),
            due_date=payload.get("due_date"),
            duration=payload.get("estimated_hours"),
            masterplan_id=payload.get("masterplan_id"),
            phase_id=payload.get("phase_id"),
            strategy_id=payload.get("strategy_id"),
            estimate_source=payload.get("estimate_source"),
            parent_task_id=payload.get("parent_task_id"),
            dependency_type=payload.get("dependency_type"),
            dependencies=payload.get("dependencies"),
            automation_type=payload.get("automation_type"),
            automation_config=payload.get("automation_config"),
            scheduled_time=payload.get("scheduled_time"),
            reminder_time=payload.get("reminder_time"),
            recurrence=payload.get("recurrence"),
            user_id=user_id,
        )
        return {
            "task_id": str(task.id) if task.id else None,
            "task_name": task.name,
            "category": task.category,
            "priority": task.priority,
            "status": getattr(task, "status", "unknown"),
            "time_spent": getattr(task, "time_spent", 0),
            "masterplan_id": getattr(task, "masterplan_id", None),
            "phase_id": getattr(task, "phase_id", None),
            "strategy_id": getattr(task, "strategy_id", None),
            "parent_task_id": getattr(task, "parent_task_id", None),
            "depends_on": getattr(task, "depends_on", []) or [],
            "dependency_type": getattr(task, "dependency_type", "hard"),
            "automation_type": getattr(task, "automation_type", None),
            "automation_config": getattr(task, "automation_config", None),
        }
    finally:
        if owns_session:
            db.close()


def _handle_task_complete(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.task_service import complete_task

    name = _task_name(payload, "sys.v1.task.complete")
    user_id = _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return {
            "task_result": complete_task(
                db=db,
                name=name,
                user_id=user_id,
                # Optional 1-5 judgements that feed WCU. Absent for any caller that cannot
                # judge — the service leaves the columns untouched rather than defaulting.
                task_complexity=payload.get("task_complexity"),
                task_difficulty=payload.get("task_difficulty"),
            )
        }
    finally:
        if owns_session:
            db.close()


def _handle_task_complete_full(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.task_service import execute_task_completion, find_task

    name = _task_name(payload, "sys.v1.task.complete_full")
    user_id = _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        # An unknown name is an error, as in `sys.v1.task.delete`. `complete_task` answers it with a
        # "not found" message inside a success, so run 2e410537 (2026-12-20) "completed" a task that
        # never existed and its plan, built on 15 tasks where 3 existed, read as working.
        if find_task(db, name, user_id=user_id) is None:
            raise ValueError(f"No task named {name!r}")
        result = execute_task_completion(
            db=db, name=name, user_id=user_id, defer_infinity=bool(payload.get("defer_infinity"))
        )
        return result if isinstance(result, dict) else {"result": result}
    finally:
        if owns_session:
            db.close()


def _handle_task_start(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.task_service import start_task

    name = _task_name(payload, "sys.v1.task.start")
    user_id = _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return {"task_start_result": {"message": start_task(db, name, user_id=user_id,
                                                            estimated_hours=payload.get("estimated_hours"))}}
    finally:
        if owns_session:
            db.close()


def _handle_task_pause(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.task_service import pause_task

    name = _task_name(payload, "sys.v1.task.pause")
    user_id = _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return {"task_pause_result": {"message": pause_task(db, name, user_id=user_id)}}
    finally:
        if owns_session:
            db.close()


def _handle_task_orchestrate(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.task_service import orchestrate_task_completion

    name = _task_name(payload, "sys.v1.task.orchestrate")
    user_id = _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return {
            "task_orchestration": orchestrate_task_completion(
                db=db,
                name=name,
                user_id=user_id,
                defer_infinity=bool(payload.get("defer_infinity")),
            )
        }
    finally:
        if owns_session:
            db.close()


def _handle_watcher_ingest(payload: dict, ctx: SyscallContext) -> dict:
    from AINDY.kernel.syscall_dispatcher import dispatch_syscall
    from AINDY.platform_layer.watcher_contract import (
        get_valid_activity_types,
        get_valid_signal_types,
    )

    signals: list = payload.get("signals") or []
    if not isinstance(signals, list) or not signals:
        raise ValueError("sys.v1.watcher.ingest requires non-empty 'signals' list")
    user_id = _context_user_id(ctx)

    db, owns_session = _session_from_context(ctx)
    try:
        for idx, sig in enumerate(signals):
            signal_type = sig.get("signal_type")
            activity_type = sig.get("activity_type")
            if signal_type not in get_valid_signal_types():
                raise ValueError(f"Signal [{idx}]: unknown signal_type {signal_type!r}")
            if activity_type not in get_valid_activity_types():
                raise ValueError(f"Signal [{idx}]: unknown activity_type {activity_type!r}")
        sc_result = dispatch_syscall(
            "sys.v1.watcher.ingest",
            {"signals": signals, "user_id": str(user_id)},
            db=db,
            user_id=str(user_id),
            capability="watcher.ingest",
        )
        if sc_result.get("status") != "success":
            raise ValueError(sc_result.get("error", "watcher.ingest failed"))
        result = sc_result.get("data") or {}
        ingest_result = result.get("watcher_ingest_result") or {}
        return {
            "watcher_ingest_result": {
                "accepted": int(ingest_result.get("accepted") or 0),
                "session_ended_count": int(ingest_result.get("session_ended_count") or 0),
            },
            "watcher_batch_user_id": result.get("watcher_batch_user_id"),
            "watcher_session_ended_count": int(result.get("watcher_session_ended_count") or 0),
        }
    except Exception:
        db.rollback()
        raise
    finally:
        if owns_session:
            db.close()


def _handle_task_get(payload: dict, ctx: SyscallContext) -> dict:
    from AINDY.db.database import SessionLocal
    from apps.tasks.services.task_service import get_task_by_id

    task_id = payload.get("task_id")
    if task_id is None:
        raise ValueError("sys.v1.task.get requires 'task_id'")
    user_id = _context_user_id(ctx)

    external_db = ctx.metadata.get("_db")
    owns_session = external_db is None
    db = external_db if external_db is not None else SessionLocal()
    try:
        task = get_task_by_id(db, task_id, user_id)
        if not task:
            raise ValueError("HTTP_404:Task not found")
        return {"task": _serialize_task(task)}
    finally:
        if owns_session:
            db.close()


def _handle_task_queue_automation(payload: dict, ctx: SyscallContext) -> dict:
    from AINDY.db.database import SessionLocal
    from apps.tasks.services.task_service import get_task_by_id, queue_task_automation

    task_id = payload.get("task_id")
    if task_id is None:
        raise ValueError("sys.v1.task.queue_automation requires 'task_id'")
    user_id = _context_user_id(ctx)

    external_db = ctx.metadata.get("_db")
    owns_session = external_db is None
    db = external_db if external_db is not None else SessionLocal()
    try:
        task = get_task_by_id(db, task_id, user_id)
        if not task:
            raise ValueError("HTTP_404:Task not found")

        if payload.get("automation_type") is not None:
            task.automation_type = payload.get("automation_type")
        if payload.get("automation_config") is not None:
            task.automation_config = payload.get("automation_config")

        db.commit()
        db.refresh(task)

        if not task.automation_type:
            raise ValueError("HTTP_422:task_automation_not_configured")

        dispatch = queue_task_automation(
            db=db,
            task=task,
            user_id=user_id,
            reason=payload.get("reason", "manual_trigger"),
        )
        if not dispatch:
            raise ValueError("HTTP_500:task_automation_dispatch_failed")
        return {"automation_task_trigger_result": dispatch}
    finally:
        if owns_session:
            db.close()


def _handle_task_get_user_tasks(payload: dict, ctx: SyscallContext) -> dict:
    from AINDY.db.database import SessionLocal
    from apps.tasks.models import Task
    from apps.tasks.services.task_service import _user_uuid

    owner_user_id = _user_uuid(_context_user_id(ctx))
    if owner_user_id is None:
        return {"tasks": []}

    external_db = ctx.metadata.get("_db")
    owns_session = external_db is None
    db = external_db if external_db is not None else SessionLocal()
    try:
        tasks = (
            db.query(Task)
            .filter(Task.user_id == owner_user_id)
            .all()
        )
        return {
            "tasks": [
                {
                    "status": task.status,
                    "end_time": (
                        task.end_time.isoformat()
                        if isinstance(task.end_time, datetime)
                        else None
                    ),
                    # Estimated effort (hours) and actual elapsed (seconds) — the
                    # Volume + Trajectory axes of the three-axis score consume these
                    # (docs/infinity/INFINITY_SCORE_MODEL.md).
                    "duration": float(task.duration or 0.0),
                    "time_spent": float(task.time_spent or 0.0),
                    # Scoring leaves a pending task that is not yet due out of the completion
                    # ratios (owner, 2026-09-26): a task that is not due is not late.
                    "due_date": (
                        task.due_date.isoformat()
                        if isinstance(task.due_date, datetime)
                        else None
                    ),
                }
                for task in tasks
            ]
        }
    finally:
        if owns_session:
            db.close()


def _handle_task_get_graph_context(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.task_service import get_task_graph_context

    user_id = payload.get("user_id") or _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return get_task_graph_context(db=db, user_id=user_id) or {}
    finally:
        if owns_session:
            db.close()


def _handle_task_count(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.public_surface_service import count_tasks

    user_id = payload.get("user_id") or _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return {
            "count": int(
                count_tasks(
                    db,
                    user_id=user_id,
                    status=payload.get("status"),
                    masterplan_id=payload.get("masterplan_id"),
                )
            )
        }
    finally:
        if owns_session:
            db.close()


def _handle_task_count_completed_since(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.public_surface_service import count_tasks_completed_since

    raw_since = payload.get("since")
    if raw_since is None:
        raise ValueError("sys.v1.task.count_completed_since requires 'since'")

    since = raw_since
    if isinstance(raw_since, str):
        normalized = raw_since.replace("Z", "+00:00")
        since = datetime.fromisoformat(normalized)
    if not isinstance(since, datetime):
        raise ValueError("sys.v1.task.count_completed_since requires 'since' as datetime or ISO string")

    user_id = payload.get("user_id") or _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return {
            "count": int(
                count_tasks_completed_since(
                    db,
                    user_id=user_id,
                    since=since,
                )
            )
        }
    finally:
        if owns_session:
            db.close()


def _handle_task_list_for_masterplan(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.public_surface_service import list_tasks_for_masterplan, task_to_dict

    masterplan_id = payload.get("masterplan_id")
    if masterplan_id is None:
        raise ValueError("sys.v1.task.list_for_masterplan requires 'masterplan_id'")

    user_id = payload.get("user_id") or _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        tasks = list_tasks_for_masterplan(
            db,
            user_id=user_id,
            masterplan_id=int(masterplan_id),
        )
        return {
            "tasks": [task_to_dict(task) for task in tasks],
            "count": len(tasks),
        }
    finally:
        if owns_session:
            db.close()


def _handle_task_delete_by_ids(payload: dict, ctx: SyscallContext) -> dict:
    from apps.tasks.services.public_surface_service import delete_tasks_by_ids

    task_ids = payload.get("task_ids")
    if not isinstance(task_ids, list):
        raise ValueError("sys.v1.task.delete_by_ids requires 'task_ids' list")

    user_id = payload.get("user_id") or _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        return {
            "deleted_count": int(
                delete_tasks_by_ids(
                    db,
                    user_id=user_id,
                    task_ids=[int(task_id) for task_id in task_ids],
                )
            )
        }
    finally:
        if owns_session:
            db.close()


def _handle_task_delete(payload: dict, ctx: SyscallContext) -> dict:
    """sys.v1.task.delete: delete one of the caller's tasks by its exact name (the agent's
    `task.delete`). The lookup is the caller's own tasks only. An unknown name is an error,
    not `deleted: false`, so a run that names a task that is not there stops and says so.

    A completed task is refused, as `sys.v1.task.delete_many` refuses it: its completion is
    history the Infinity score was computed from, and an agent does not erase that."""
    from apps.tasks.services.public_surface_service import delete_tasks_by_ids
    from apps.tasks.services.task_service import find_task

    name = _task_name(payload, "sys.v1.task.delete")
    user_id = _context_user_id(ctx)
    db, owns_session = _session_from_context(ctx)
    try:
        target = find_task(db, name, user_id=user_id)
        if target is None:
            raise ValueError(f"No task named {name!r}")
        if target.status == "completed":
            raise ValueError(f"Task {name!r} is completed; completed tasks are kept, not deleted")
        deleted = delete_tasks_by_ids(db, user_id=user_id, task_ids=[target.id])
        db.commit()
        return {"deleted": deleted == 1, "task_name": target.name}
    finally:
        if owns_session:
            db.close()


def _handle_task_sequence(payload: dict, ctx: SyscallContext) -> dict:
    """sys.v1.task.sequence: order the caller's named tasks, each waiting on the one before it
    (COGNITIVE_OPERATIONS_SPEC §4.2, the agent's `task.sequence`). Names, like `task.complete`:
    a step cannot read an earlier step's ids (FR-46). An unknown name or a cycle is an error."""
    from apps.tasks.services.task_service import sequence_tasks

    names = payload.get("task_names")
    if not isinstance(names, list):
        raise ValueError("sys.v1.task.sequence requires 'task_names', a list in order")
    db, owns_session = _session_from_context(ctx)
    try:
        try:
            return sequence_tasks(db, user_id=_context_user_id(ctx), names=names)
        except LookupError as exc:
            raise ValueError(str(exc)) from None
    finally:
        if owns_session:
            db.close()


def register_task_syscall_handlers() -> None:
    register_syscall(
        name="sys.v1.task.delete_many",
        handler=_handle_task_delete_many,
        capability="task.delete",
        description=(
            "Delete the named tasks within one masterplan. Refuses completed rows — that is "
            "work someone did, and WCU accrues from it."
        ),
        input_schema={
            "required": ["masterplan_id", "task_ids"],
            "properties": {
                "masterplan_id": {"type": "integer"},
                "task_ids": {"type": "array"},
            },
        },
        output_schema={
            "required": ["deleted"],
            "properties": {
                "deleted": {"type": "integer"},
                "refused_completed": {"type": "integer"},
            },
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.move_to_plan",
        handler=_handle_task_move_to_plan,
        capability="task.update",
        description=(
            "Move a plan's open tasks to a new version of it (a revise). Completed tasks stay where they were done. "
            "Masterplan decides; tasks writes."
        ),
        input_schema={
            "required": ["from_masterplan_id", "to_masterplan_id", "task_ids"],
            "properties": {
                "from_masterplan_id": {"type": "integer"},
                "to_masterplan_id": {"type": "integer"},
                "task_ids": {"type": "array"},
                "phase_map": {"type": "object"},
            },
        },
        output_schema={
            "required": ["moved"],
            "properties": {"moved": {"type": "integer"}, "refused_completed": {"type": "integer"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.set_strategy",
        handler=_handle_task_set_strategy,
        capability="task.update",
        description="Attach tasks to a plan strategy (and its phase). Masterplan decides; tasks writes.",
        input_schema={
            "required": ["masterplan_id", "strategy_id", "task_ids"],
            "properties": {
                "masterplan_id": {"type": "integer"},
                "strategy_id": {"type": "string"},
                "phase_id": {"type": "string"},
                "task_ids": {"type": "array"},
            },
        },
        output_schema={
            "required": ["attached"],
            "properties": {"attached": {"type": "integer"}, "requested": {"type": "integer"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.set_phase",
        handler=_handle_task_set_phase,
        capability="task.update",
        description=(
            "Attach the named tasks to a plan phase. Takes explicit ids — which tasks belong "
            "in a phase is a masterplan judgement."
        ),
        input_schema={
            "required": ["masterplan_id", "phase_id", "task_ids"],
            "properties": {
                "masterplan_id": {"type": "integer"},
                "phase_id": {"type": "string"},
                "task_ids": {"type": "array"},
            },
        },
        output_schema={
            "required": ["attached"],
            "properties": {
                "attached": {"type": "integer"},
                "requested": {"type": "integer"},
            },
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.release_from_strategy",
        handler=_handle_task_release_from_strategy,
        capability="task.update",
        description=(
            "Detach incomplete tasks from an abandoned or displaced strategy. Completed tasks "
            "are deliberately untouched — the work happened."
        ),
        input_schema={
            "required": ["strategy_id"],
            "properties": {"strategy_id": {"type": "string"}},
        },
        output_schema={
            "required": ["released", "completed_kept"],
            "properties": {
                "released": {"type": "integer"},
                "completed_kept": {"type": "integer"},
            },
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.create",
        handler=_handle_task_create,
        capability="task.create",
        description="Create a task.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.complete",
        handler=_handle_task_complete,
        capability="task.complete",
        description="Mark task complete.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.complete_full",
        handler=_handle_task_complete_full,
        capability="task.complete_full",
        description="Full task completion with orchestration.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.start",
        handler=_handle_task_start,
        capability="task.start",
        description="Start a task.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.pause",
        handler=_handle_task_pause,
        capability="task.pause",
        description="Pause a task.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.orchestrate",
        handler=_handle_task_orchestrate,
        capability="task.orchestrate",
        description="Post-completion task orchestration.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.get",
        handler=_handle_task_get,
        capability="task.read",
        description="Get a task by ID for the current user.",
        input_schema={
            "required": ["task_id"],
            "properties": {
                "task_id": {"type": "integer"},
                "user_id": {"type": "string"},
            },
        },
        output_schema={
            "required": ["task"],
            "properties": {"task": {"type": "dict"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.queue_automation",
        handler=_handle_task_queue_automation,
        capability="task.write",
        description="Update task automation settings and queue task automation.",
        input_schema={
            "required": ["task_id"],
            "properties": {
                "task_id": {"type": "integer"},
                "automation_type": {"type": "string"},
                "automation_config": {"type": "dict"},
                "reason": {"type": "string"},
                "user_id": {"type": "string"},
            },
        },
        output_schema={
            "required": ["automation_task_trigger_result"],
            "properties": {"automation_task_trigger_result": {"type": "dict"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.get_user_tasks",
        handler=_handle_task_get_user_tasks,
        capability="task.read",
        description="Return the minimal task snapshot analytics needs for scoring.",
        input_schema={
            "properties": {
                "user_id": {"type": "string"},
            },
        },
        output_schema={
            "required": ["tasks"],
            "properties": {"tasks": {"type": "array"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.tasks.get_graph_context",
        handler=_handle_task_get_graph_context,
        capability="task.read",
        description="Return the task graph context for the current user.",
        input_schema={
            "required": ["user_id"],
            "properties": {
                "user_id": {"type": "string"},
            },
        },
        output_schema={
            "properties": {
                "nodes": {"type": "dict"},
                "ready": {"type": "array"},
                "blocked": {"type": "array"},
                "critical_path": {"type": "array"},
                "critical_weight": {"type": "dict"},
                "critical_duration": {"type": "dict"},
            },
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.count",
        handler=_handle_task_count,
        capability="task.read",
        description="Count tasks for the current user.",
        input_schema={
            "properties": {
                "user_id": {"type": "string"},
                "status": {"type": "string"},
                "masterplan_id": {"type": "integer"},
            },
        },
        output_schema={
            "required": ["count"],
            "properties": {"count": {"type": "integer"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.count_completed_since",
        handler=_handle_task_count_completed_since,
        capability="task.read",
        description="Count completed tasks for the current user since a timestamp.",
        input_schema={
            "required": ["since"],
            "properties": {
                "user_id": {"type": "string"},
                "since": {"type": "string"},
            },
        },
        output_schema={
            "required": ["count"],
            "properties": {"count": {"type": "integer"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.list_for_masterplan",
        handler=_handle_task_list_for_masterplan,
        capability="task.read",
        description="List tasks associated with one masterplan for the current user.",
        input_schema={
            "required": ["masterplan_id"],
            "properties": {
                "user_id": {"type": "string"},
                "masterplan_id": {"type": "integer"},
            },
        },
        output_schema={
            "required": ["tasks"],
            "properties": {"tasks": {"type": "array"}, "count": {"type": "integer"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.sequence",
        handler=_handle_task_sequence,
        capability="task.update",
        description="Order the caller's named tasks: each waits on the one before it (a hard dependency).",
        input_schema={
            "required": ["task_names"],
            "properties": {"task_names": {"type": "array"}},
        },
        output_schema={"required": ["sequenced"], "properties": {"sequenced": {"type": "array"}}},
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.delete",
        handler=_handle_task_delete,
        capability="task.delete",
        description="Delete one of the caller's tasks by its exact name.",
        input_schema={
            "required": ["task_name"],
            "properties": {"task_name": {"type": "string"}},
        },
        output_schema={
            "required": ["deleted", "task_name"],
            "properties": {"deleted": {"type": "boolean"}, "task_name": {"type": "string"}},
        },
        stable=False,
    )
    register_syscall(
        name="sys.v1.task.delete_by_ids",
        handler=_handle_task_delete_by_ids,
        capability="task.write",
        description="Delete tasks by ID for the current user.",
        input_schema={
            "required": ["task_ids"],
            "properties": {
                "user_id": {"type": "string"},
                "task_ids": {"type": "array"},
            },
        },
        output_schema={
            "required": ["deleted_count"],
            "properties": {"deleted_count": {"type": "integer"}},
        },
        stable=False,
    )
    logger.info(
        "[task_syscalls] registered task lifecycle, graph, and task read automation syscalls"
    )
