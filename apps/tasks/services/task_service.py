# /services/task_services.py
import logging
import os
import socket
import uuid
from collections import deque
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from AINDY.db.database import SessionLocal
from AINDY.db.models.background_task_lease import BackgroundTaskLease
from apps.tasks.models import Task
from AINDY.core.system_event_service import emit_system_event
from apps.tasks.events import TaskEventTypes as SystemEventTypes
from apps.tasks.services.analytics_bridge import (
    save_calculation_via_syscall,
)
from apps.tasks.services.masterplan_bridge import (
    assert_masterplan_owned_via_syscall,
    get_active_masterplan_via_syscall,
    get_eta_via_syscall,
    recalculate_wcu_via_syscall,
    resolve_phase_via_syscall,
)

logger = logging.getLogger(__name__)


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _ensure_aware_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _user_uuid(user_id: str | uuid.UUID | None) -> uuid.UUID | None:
    if not user_id:
        return None
    return uuid.UUID(str(user_id))


def _emit_task_event(
    db: Session,
    *,
    event_type: str,
    user_id: str | uuid.UUID | None,
    payload: dict[str, Any],
) -> None:
    """Persist task lifecycle events on an isolated session."""
    event_db = SessionLocal()
    try:
        emit_system_event(
            db=event_db,
            event_type=event_type,
            user_id=user_id,
            payload=payload,
            source="task",
        )
    except Exception as exc:
        logger.warning("[task] system event emit failed (%s): %s", event_type, exc)
    finally:
        event_db.close()


def _commit_eu_hook(db: Session) -> None:
    """Commit the execution-unit write an EU hook just made.

    TASK-EU-NOT-PERSISTED-1 — `ExecutionUnitService.create` / `update_status` only FLUSH. Every
    hook in this module runs AFTER the function's own `db.commit()` for the task row, so the
    unit's write was the last thing on the session, and on the syscall path the handler owns
    that session and closes it without committing (`_session_from_context` → `SessionLocal()`,
    because `make_syscall_ctx_from_flow` carries no `_db`). The task row landed; the unit was
    rolled back — 0 task units persisted between 2026-09-06 and 2026-09-16, and the
    start/pause/complete hooks had nothing to move. Same mechanism as runtime FR-30, on our side.

    Committing here is consistent with the rest of this module, which already commits the
    caller's session for the task row itself.
    """
    db.commit()


def _serialize_dependency(task_id: int, dependency_type: str = "hard") -> dict[str, Any]:
    return {"task_id": int(task_id), "dependency_type": dependency_type or "hard"}


def _normalize_dependencies(dependencies: list[Any] | None) -> list[dict[str, Any]]:
    normalized: list[dict[str, Any]] = []
    for dependency in dependencies or []:
        if isinstance(dependency, dict):
            task_id = dependency.get("task_id")
            dep_type = dependency.get("dependency_type", "hard")
        else:
            task_id = getattr(dependency, "task_id", None)
            dep_type = getattr(dependency, "dependency_type", "hard")
        if task_id is None:
            continue
        normalized.append(_serialize_dependency(int(task_id), str(dep_type or "hard")))
    return normalized


def _dependency_ids(task: Task) -> list[int]:
    ids: list[int] = []
    for dependency in task.depends_on or []:
        if isinstance(dependency, dict) and dependency.get("task_id") is not None:
            ids.append(int(dependency["task_id"]))
    if task.parent_task_id is not None and int(task.parent_task_id) not in ids:
        ids.append(int(task.parent_task_id))
    return ids


def _validate_dependencies(
    db: Session,
    owner_user_id: uuid.UUID,
    dependencies: list[dict[str, Any]],
    parent_task_id: int | None,
) -> None:
    referenced_ids = {int(item["task_id"]) for item in dependencies}
    if parent_task_id is not None:
        referenced_ids.add(int(parent_task_id))
    if not referenced_ids:
        return
    existing_ids = {
        task_id
        for (task_id,) in db.query(Task.id).filter(
            Task.user_id == owner_user_id,
            Task.id.in_(referenced_ids),
        ).all()
    }
    missing = sorted(referenced_ids - existing_ids)
    if missing:
        raise ValueError(f"dependencies_not_found:{','.join(str(item) for item in missing)}")


def _dependencies_complete(db: Session, task: Task, user_id: str | uuid.UUID | None) -> bool:
    dependency_ids = _dependency_ids(task)
    if not dependency_ids:
        return True
    owner_user_id = _user_uuid(user_id)
    completed = (
        db.query(Task)
        .filter(
            Task.user_id == owner_user_id,
            Task.id.in_(dependency_ids),
            Task.status == "completed",
        )
        .count()
    )
    return completed == len(set(dependency_ids))


def _recompute_task_status(db: Session, task: Task, user_id: str | uuid.UUID | None) -> str:
    if task.status == "completed":
        return task.status
    if _dependencies_complete(db, task, user_id=user_id):
        if task.status == "blocked":
            task.status = "pending"
    else:
        if task.status in {"pending", "paused"}:
            task.status = "blocked"
    return task.status


def _as_effort_hours(value: Any) -> float:
    """Coerce an estimated-effort value to non-negative hours (0.0 on bad input)."""
    try:
        hours = float(value)
    except (TypeError, ValueError):
        return 0.0
    return hours if hours > 0 else 0.0


def build_task_graph(tasks: list[Task]) -> dict[str, Any]:
    nodes = {
        int(task.id): {
            "task_id": int(task.id),
            "name": task.name,
            "priority": task.priority,
            "status": task.status,
            "depends_on": _dependency_ids(task),
            "automation_type": getattr(task, "automation_type", None),
            "masterplan_id": getattr(task, "masterplan_id", None),
        "phase_id": getattr(task, "phase_id", None),
        "strategy_id": getattr(task, "strategy_id", None),
            "duration": _as_effort_hours(getattr(task, "duration", 0.0)),
            # WCU inputs (Work Complexity Units) — additive; consumed by the masterplan
            # wcu_service via the sys.v1.tasks.get_graph_context syscall (no cross-app import).
            "task_complexity": int(getattr(task, "task_complexity", 1) or 1),
            "task_difficulty": int(getattr(task, "task_difficulty", 1) or 1),
        }
        for task in tasks
    }
    downstream = {task_id: [] for task_id in nodes}
    indegree = {task_id: 0 for task_id in nodes}
    for task_id, node in nodes.items():
        for dependency_id in node["depends_on"]:
            if dependency_id not in nodes:
                continue
            downstream[dependency_id].append(task_id)
            indegree[task_id] += 1

    queue = deque(sorted(task_id for task_id, degree in indegree.items() if degree == 0))
    topo_order: list[int] = []
    while queue:
        current = queue.popleft()
        topo_order.append(current)
        for child_id in downstream[current]:
            indegree[child_id] -= 1
            if indegree[child_id] == 0:
                queue.append(child_id)

    if len(topo_order) != len(nodes):
        raise ValueError("task_dependency_cycle_detected")

    critical_weight = {task_id: 1 for task_id in nodes}
    for task_id in reversed(topo_order):
        children = downstream[task_id]
        if children:
            critical_weight[task_id] = 1 + max(critical_weight[child_id] for child_id in children)

    # Duration-weighted critical path (hours of *remaining* work along the longest
    # downstream chain). Completed nodes contribute 0 so the chain reflects effort
    # still to do; mirrors ``critical_weight`` but in continuous time.
    def _remaining_effort(task_id: int) -> float:
        node = nodes[task_id]
        return 0.0 if node["status"] == "completed" else float(node["duration"])

    critical_duration = {task_id: _remaining_effort(task_id) for task_id in nodes}
    for task_id in reversed(topo_order):
        children = downstream[task_id]
        if children:
            critical_duration[task_id] = _remaining_effort(task_id) + max(
                critical_duration[child_id] for child_id in children
            )

    ready = [
        task_id
        for task_id in topo_order
        if nodes[task_id]["status"] in {"pending", "paused", "in_progress"}
        and all(
            nodes[dependency_id]["status"] == "completed"
            for dependency_id in nodes[task_id]["depends_on"]
            if dependency_id in nodes
        )
    ]
    blocked = [
        task_id
        for task_id in topo_order
        if nodes[task_id]["status"] != "completed" and task_id not in ready
    ]
    return {
        "nodes": nodes,
        "downstream": downstream,
        "topological_order": topo_order,
        "critical_weight": critical_weight,
        "critical_duration": critical_duration,
        "ready": ready,
        "blocked": blocked,
    }


def get_task_graph_context(db: Session, user_id: str | uuid.UUID | None) -> dict[str, Any]:
    owner_user_id = _user_uuid(user_id)
    if not owner_user_id:
        return {"nodes": {}, "ready": [], "blocked": [], "critical_path": []}
    tasks = db.query(Task).filter(Task.user_id == owner_user_id).order_by(Task.id.asc()).all()
    if not tasks:
        return {"nodes": {}, "ready": [], "blocked": [], "critical_path": []}
    graph = build_task_graph(tasks)
    critical_path = sorted(
        graph["ready"],
        key=lambda task_id: (
            -graph["critical_weight"].get(task_id, 0),
            0 if graph["nodes"][task_id]["priority"] == "high" else 1 if graph["nodes"][task_id]["priority"] == "medium" else 2,
            task_id,
        ),
    )
    return {
        "nodes": graph["nodes"],
        "ready": critical_path,
        "blocked": graph["blocked"],
        "critical_path": critical_path,
        "critical_weight": graph["critical_weight"],
        "critical_duration": graph["critical_duration"],
    }


def get_next_ready_task(db: Session, user_id: str | uuid.UUID | None) -> dict[str, Any] | None:
    context = get_task_graph_context(db, user_id)
    task_id = next(iter(context.get("critical_path") or []), None)
    if task_id is None:
        return None
    node = (context.get("nodes") or {}).get(task_id)
    if not node:
        return None
    return {
        "task_id": task_id,
        "name": node["name"],
        "priority": node["priority"],
        "status": node["status"],
        "critical_weight": (context.get("critical_weight") or {}).get(task_id, 1),
    }


def _unlock_downstream_tasks(db: Session, task: Task, user_id: str | uuid.UUID | None) -> list[dict[str, Any]]:
    owner_user_id = _user_uuid(user_id)
    unlocked: list[dict[str, Any]] = []
    candidates = (
        db.query(Task)
        .filter(Task.user_id == owner_user_id, Task.status.in_(["blocked", "pending", "paused"]))
        .all()
    )
    for candidate in candidates:
        if task.id not in _dependency_ids(candidate):
            continue
        previous_status = candidate.status
        new_status = _recompute_task_status(db, candidate, user_id=user_id)
        if previous_status == "blocked" and new_status == "pending":
            unlocked.append({"task_id": candidate.id, "name": candidate.name, "status": candidate.status})
    return unlocked


# Lease constants kept for _acquire/_release helpers used during startup
_BACKGROUND_LEASE_NAME = "task_background_runner"
_BACKGROUND_OWNER_ID = None
_BACKGROUND_LEASE_TTL_SECONDS = 120


def _get_instance_id() -> str:
    return (
        os.environ.get("INSTANCE_ID")
        or os.environ.get("HOSTNAME")
        or socket.gethostname()
        or "unknown-instance"
    )


def _acquire_background_lease(log: logging.Logger | None = None) -> bool:
    log = log or logger
    instance_id = _get_instance_id()
    now = _now_utc()
    expires_at = now + timedelta(seconds=_BACKGROUND_LEASE_TTL_SECONDS)
    db = SessionLocal()
    try:
        lease = (
            db.query(BackgroundTaskLease)
            .filter(BackgroundTaskLease.name == _BACKGROUND_LEASE_NAME)
            .with_for_update(nowait=False)
            .first()
        )
        if lease:
            lease_expires_at = _ensure_aware_utc(lease.expires_at)
            if lease_expires_at and lease_expires_at > now and lease.owner_id != instance_id:
                log.warning(
                    "Background task lease held by %s (expires_at=%s).",
                    lease.owner_id,
                    lease_expires_at.isoformat(),
                )
                return False
            lease.owner_id = instance_id
            lease.acquired_at = now
            lease.heartbeat_at = now
            lease.expires_at = expires_at
        else:
            lease = BackgroundTaskLease(
                name=_BACKGROUND_LEASE_NAME,
                owner_id=instance_id,
                acquired_at=now,
                heartbeat_at=now,
                expires_at=expires_at,
            )
            db.add(lease)
        db.commit()
        global _BACKGROUND_OWNER_ID
        _BACKGROUND_OWNER_ID = instance_id
        log.info("Background task lease acquired by %s.", instance_id)
        return True
    except Exception as exc:
        db.rollback()
        log.warning("Failed to acquire background task lease: %s", exc)
        return False
    finally:
        db.close()


def _refresh_background_lease(log: logging.Logger | None = None) -> bool:
    log = log or logger
    instance_id = _BACKGROUND_OWNER_ID or _get_instance_id()
    now = _now_utc()
    expires_at = now + timedelta(seconds=_BACKGROUND_LEASE_TTL_SECONDS)
    db = SessionLocal()
    try:
        lease = (
            db.query(BackgroundTaskLease)
            .filter(BackgroundTaskLease.name == _BACKGROUND_LEASE_NAME)
            .with_for_update(nowait=False)
            .first()
        )
        if not lease or lease.owner_id != instance_id:
            log.warning("Background task lease lost (owner=%s).", getattr(lease, "owner_id", None))
            return False
        lease.heartbeat_at = now
        lease.expires_at = expires_at
        db.commit()
        return True
    except Exception as exc:
        db.rollback()
        log.warning("Failed to refresh background task lease: %s", exc)
        return False
    finally:
        db.close()


def _release_background_lease(log: logging.Logger | None = None) -> None:
    log = log or logger
    instance_id = _BACKGROUND_OWNER_ID or _get_instance_id()
    db = SessionLocal()
    try:
        lease = (
            db.query(BackgroundTaskLease)
            .filter(BackgroundTaskLease.name == _BACKGROUND_LEASE_NAME)
            .first()
        )
        if lease and lease.owner_id == instance_id:
            current_time = _now_utc()
            lease.expires_at = current_time
            lease.heartbeat_at = current_time
            db.commit()
            log.info("Background task lease released by %s.", instance_id)
    except Exception as exc:
        db.rollback()
        log.warning("Failed to release background task lease: %s", exc)
    finally:
        db.close()


# ----------------------------
# Core CRUD Task Management
# ----------------------------


def create_task(
    db: Session,
    name: str,
    category="general",
    priority="medium",
    due_date=None,
    duration: float | None = None,
    masterplan_id: int | None = None,
    parent_task_id: int | None = None,
    dependency_type: str = "hard",
    dependencies=None,
    automation_type: str | None = None,
    automation_config: dict[str, Any] | None = None,
    scheduled_time=None,
    reminder_time=None,
    recurrence=None,
    user_id: str | uuid.UUID | None = None,
    phase_id: str | None = None,
    strategy_id: str | None = None,
    estimate_source: str | None = None,
):
    """Creates a new task entry in the database. `estimate_source="agent"` marks the estimate as the agent's
    (SELF_TRUST_CALIBRATION_SPEC §5.5); anything else that carries an estimate is the person's."""
    owner_user_id = _user_uuid(user_id)
    if not owner_user_id:
        raise ValueError("user_id is required to create a task")
    if masterplan_id is not None:
        assert_masterplan_owned_via_syscall(masterplan_id, str(owner_user_id), db)
        # ★ A plan task lands on the plan's current phase unless the caller names one.
        # Masterplan decides which (`sys.v1.masterplan.resolve_phase`); tasks writes it. A
        # task with no phase is invisible to the strategy layer — it neither counts toward a
        # phase's completion nor brings a dismissed advance proposal back — and until now
        # every task created from the task screen was exactly that.
        phase_id, strategy_id = resolve_phase_via_syscall(
            masterplan_id, str(owner_user_id), db, phase_id=phase_id, strategy_id=strategy_id
        )
    elif phase_id or strategy_id:
        raise ValueError("phase_id and strategy_id require a masterplan_id")
    normalized_dependencies = _normalize_dependencies(dependencies)
    _validate_dependencies(db, owner_user_id, normalized_dependencies, parent_task_id)
    effort = _as_effort_hours(duration)
    by_agent = estimate_source == "agent"
    task = Task(
        name=name,
        category=category,
        priority=priority,
        due_date=due_date,
        masterplan_id=masterplan_id,
        phase_id=phase_id,
        strategy_id=strategy_id,
        parent_task_id=parent_task_id,
        depends_on=normalized_dependencies,
        dependency_type=dependency_type or "hard",
        automation_type=automation_type,
        automation_config=automation_config,
        scheduled_time=scheduled_time,
        reminder_time=reminder_time,
        recurrence=recurrence,
        user_id=owner_user_id,
        duration=effort,
        estimate_source=("agent" if by_agent else "person") if effort > 0 else None,
        agent_estimate_hours=effort if by_agent and effort > 0 else None,
        time_spent=0,
        task_complexity=1,
        skill_level=1,
        ai_utilization=1,
        task_difficulty=1,
        status="pending",
    )
    _recompute_task_status(db, task, user_id=owner_user_id)
    db.add(task)
    db.commit()
    db.refresh(task)
    logger.info("Created task: %s", task.name)
    _emit_task_event(
        db,
        event_type=SystemEventTypes.TASK_CREATED,
        user_id=owner_user_id,
        payload={"task_id": task.id, "name": task.name, "category": task.category},
    )
    try:
        from AINDY.core.execution_unit_service import ExecutionUnitService
        ExecutionUnitService(db).create(
            eu_type="task",
            user_id=owner_user_id,
            source_type="task",
            source_id=str(task.id),
            status="pending",
            extra={"task_name": task.name, "category": task.category, "priority": task.priority},
        )
        _commit_eu_hook(db)
    except Exception as _eu_exc:
        logger.warning("[EU] task create hook — non-fatal | error=%s", _eu_exc)
    return task


def find_task(db: Session, name: str, user_id: str | uuid.UUID | None):
    """Find a task by name."""
    if not user_id:
        return None
    return db.query(Task).filter(Task.name == name, Task.user_id == _user_uuid(user_id)).first()


def start_task(db: Session, name: str, user_id: str | uuid.UUID | None, estimated_hours: Any = None):
    """Start tracking time for a task.

    `estimated_hours` is the person's own estimate, asked for when the timer first starts on a task that has none of
    theirs (SELF_TRUST_CALIBRATION_SPEC §5.4). Taken only before any work is timed, so it is a declaration, not a
    report; on an agent's task it becomes the working estimate and the agent's figure stays in
    `agent_estimate_hours`."""
    task = find_task(db, name, user_id=user_id)
    if not task:
        return f"Task '{name}' not found."
    own = _as_effort_hours(estimated_hours)
    if own > 0 and task.estimate_source != "person" and not (task.time_spent or 0) and not task.start_time:
        task.duration = own
        task.estimate_source = "person"
    if not _dependencies_complete(db, task, user_id=user_id):
        _recompute_task_status(db, task, user_id=user_id)
        db.commit()
        return f"Task '{name}' is blocked until dependencies complete."

    if not getattr(task, "start_time", None):
        task.start_time = datetime.now()
        task.status = "in_progress"
        db.commit()
        _emit_task_event(
            db,
            event_type=SystemEventTypes.TASK_STARTED,
            user_id=_user_uuid(user_id),
            payload={"task_id": task.id, "name": task.name},
        )
        try:
            from AINDY.core.execution_unit_service import ExecutionUnitService
            _eus = ExecutionUnitService(db)
            _eu = _eus.get_by_source("task", str(task.id))
            if _eu:
                _eus.update_status(_eu.id, "executing")
                _commit_eu_hook(db)
        except Exception as _eu_exc:
            logger.warning("[EU] task start hook — non-fatal | error=%s", _eu_exc)
        return f"Started task: {task.name}"
    return f"Task '{name}' already started."


def pause_task(db: Session, name: str, user_id: str | uuid.UUID | None):
    """Pause an in-progress task."""
    task = find_task(db, name, user_id=user_id)
    if not task:
        return "Task not found."

    if getattr(task, "status", None) == "in_progress":
        now = datetime.now()
        duration = (now - task.start_time).total_seconds()
        task.time_spent += duration
        task.status = "paused"
        db.commit()
        _emit_task_event(
            db,
            event_type=SystemEventTypes.TASK_PAUSED,
            user_id=_user_uuid(user_id),
            payload={"task_id": task.id, "name": task.name},
        )
        try:
            from AINDY.core.execution_unit_service import ExecutionUnitService
            _eus = ExecutionUnitService(db)
            _eu = _eus.get_by_source("task", str(task.id))
            if _eu:
                _eus.update_status(_eu.id, "waiting")
                _commit_eu_hook(db)
        except Exception as _eu_exc:
            logger.warning("[EU] task pause hook — non-fatal | error=%s", _eu_exc)
        return f"Paused task: {task.name}"
    return f"Task '{name}' is not in progress."


# Sentinel prefix for the idempotent-completion no-op return. `task_orchestrate` matches
# on this to decide whether the orchestration chain should run, so the two must agree —
# hence a shared constant rather than a bare string compared in two files.
TASK_ALREADY_COMPLETED_PREFIX = "Task already completed:"


# Both are 1-5, matching the scale `analytics/schemas/analytics_inputs.py` already documents
# for the same two concepts. Declared here because the Task columns carry no constraint of
# their own — they are plain Integers defaulting to 1.
WCU_JUDGEMENT_MIN = 1
WCU_JUDGEMENT_MAX = 5


def _validated_judgement(value, field: str) -> int | None:
    """A 1-5 judgement, or None when not supplied. Out-of-range is an error, not a clamp."""
    if value is None:
        return None
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValueError(f"{field} must be an integer between {WCU_JUDGEMENT_MIN} and {WCU_JUDGEMENT_MAX}")
    if not (WCU_JUDGEMENT_MIN <= number <= WCU_JUDGEMENT_MAX):
        raise ValueError(f"{field} must be between {WCU_JUDGEMENT_MIN} and {WCU_JUDGEMENT_MAX}, got {number}")
    return number


def complete_task(
    db: Session,
    name: str,
    user_id: str = None,
    *,
    task_complexity=None,
    task_difficulty=None,
):
    """
    Mark task complete and persist the primary domain mutation.

    ★ `task_complexity` and `task_difficulty` are collected HERE, at completion, rather than
    at creation. Both feed WCU — `effort_hours x complexity x difficulty` — and both were
    permanently 1 because nothing ever set them, which quietly reduced Work Complexity Units
    to estimated hours (`MASTERPLAN_GOAL_ATTAINMENT_SPEC` §4b).

    Completion is the right moment because difficulty guessed up front is a guess and
    difficulty recorded afterwards is an observation — and WCU only accrues from completed
    tasks, so nothing is lost by waiting. Optional on purpose: an agent-driven or scripted
    completion that cannot judge should leave the columns alone rather than invent a middle
    value, which is the failure mode the worth-declaration spec is built around.
    """
    owner_user_id = _user_uuid(user_id)
    task = find_task(db, name, user_id=user_id)
    if not task:
        return "Task not found."
    if task.status == "completed":
        # Idempotent completion: a repeated complete on an already-completed task
        # must NOT re-fire the side-effect chain — the TASK_COMPLETED event, the
        # downstream unlock, the ExecutionUnit update, and the time_spent re-accrual.
        # Re-firing them double-counts the signal substrate the Infinity loop
        # depends on. Return a no-op result.
        #
        # ★ This guard does NOT cover the Infinity re-score or the completion memory
        # capture, and an earlier version of this comment claimed it did. Those live in
        # `orchestrate_task_completion`, which the `task_completion` flow runs as a
        # SIBLING node (`task_validate -> task_complete -> task_orchestrate`), not as
        # something this function calls. Returning early here stops the mutation and
        # leaves the orchestration to run anyway.
        #
        # Verified live 2026-09-06: `tasks.complete` was invoked 4x for one task (three
        # of them 21ms apart), this guard correctly no-op'd 3 of them, and the flow still
        # ran 4 full orchestrations — 2 of which reached `calculate_infinity_score` and
        # wrote duplicate `score_history` + `three_axis_shadow_records` rows. The skip
        # decision therefore belongs in `task_orchestrate`, which is the only place that
        # can see this return value. See TASK-COMPLETE-ORCHESTRATE-REFIRE-1.
        return f"{TASK_ALREADY_COMPLETED_PREFIX} {task.name}"
    if not _dependencies_complete(db, task, user_id=user_id):
        _recompute_task_status(db, task, user_id=user_id)
        db.commit()
        raise ValueError(f"task_blocked:{task.name}")

    # Validate BEFORE any mutation: a bad judgement must not leave a half-completed task.
    complexity = _validated_judgement(task_complexity, "task_complexity")
    difficulty = _validated_judgement(task_difficulty, "task_difficulty")

    now = datetime.now()
    if getattr(task, "start_time", None):
        task.time_spent += (now - task.start_time).total_seconds()

    # Only written when supplied — an omitted judgement leaves the existing value rather than
    # overwriting a real one with a default.
    if complexity is not None:
        task.task_complexity = complexity
    if difficulty is not None:
        task.task_difficulty = difficulty

    task.status = "completed"
    task.end_time = now
    unlocked_tasks = _unlock_downstream_tasks(db, task, user_id=user_id)
    db.commit()
    _emit_task_event(
        db,
        event_type=SystemEventTypes.TASK_COMPLETED,
        user_id=owner_user_id,
        payload={"task_id": task.id, "name": task.name},
    )
    try:
        from AINDY.core.execution_unit_service import ExecutionUnitService
        _eus = ExecutionUnitService(db)
        _eu = _eus.get_by_source("task", str(task.id))
        if _eu:
            # A paused task's unit is `waiting`, and the runtime's transition table has no
            # waiting -> completed edge — by design (runtime DEC-021, 2.19.0): `waiting` means
            # parked on an event, work unfinished, and the truthful exit is to resume first.
            # `resume_execution_unit` is the runtime's own wake path: waiting -> resumed ->
            # executing, clearing `wait_condition`. It is idempotent (a no-op on resumed /
            # executing / completed), so it is safe to call unconditionally. The previous
            # shape here stepped waiting -> executing directly, which worked but skipped the
            # `resumed` state the audit trail expects.
            if _eu.status == "waiting":
                _eus.resume_execution_unit(_eu.id)
            _eus.update_status(_eu.id, "completed")
            _commit_eu_hook(db)
    except Exception as _eu_exc:
        logger.warning("[EU] task complete hook — non-fatal | error=%s", _eu_exc)

    # Persist raw elapsed time (seconds) at completion. NOTE: this is actual
    # elapsed time, not the Infinity "execution_speed" KPI (a 0-100 velocity
    # score computed in analytics/scoring/infinity_service.py) — hence the
    # explicit, unit-tagged metric name to avoid conflating the two.
    save_calculation_via_syscall(
        db,
        "Task Time Spent (seconds)",
        task.time_spent,
        user_id=str(owner_user_id),
    )

    unlocked_names = ", ".join(item["name"] for item in unlocked_tasks)
    if unlocked_names:
        return f"Completed task: {task.name} | unlocked: {unlocked_names}"
    return f"Completed task: {task.name}"


def get_task_by_id(db: Session, task_id: int, user_id: str | uuid.UUID | None) -> Task | None:
    owner_user_id = _user_uuid(user_id)
    if not owner_user_id:
        return None
    return (
        db.query(Task)
        .filter(Task.id == int(task_id), Task.user_id == owner_user_id)
        .first()
    )


def queue_task_automation(
    db: Session,
    task: Task,
    user_id: str | uuid.UUID | None,
    *,
    reason: str,
) -> dict[str, Any] | None:
    if not task or not getattr(task, "automation_type", None):
        return None
    owner_user_id = _user_uuid(user_id)
    if not owner_user_id:
        return None

    from AINDY.core.execution_dispatcher import dispatch_autonomous_job

    payload = {
        "task_id": task.id,
        "task_name": task.name,
        "masterplan_id": task.masterplan_id,
        "automation_type": task.automation_type,
        "automation_config": task.automation_config or {},
        "user_id": str(owner_user_id),
    }
    return dispatch_autonomous_job(
        task_name="automation.execute",
        payload=payload,
        user_id=owner_user_id,
        source="masterplan_task" if task.masterplan_id else "task_automation",
        trigger_type="system",
        trigger_context={
            "goal": f"task:{task.name}",
            "importance": 0.7 if task.priority == "high" else 0.5 if task.priority == "medium" else 0.3,
            "reason": reason,
            "masterplan_id": task.masterplan_id,
        },
    ).envelope


def _recalculate_active_masterplan_eta(db: Session, owner_user_id) -> tuple[bool, Any, Any]:
    """Recalculate the active MasterPlan's ETA after a task change.

    Returns ``(eta_recalculated, masterplan_id, projection)``. The projection is
    the (now cascade-aware) ETA payload so callers can surface refreshed
    MasterPlan projection data on task completion (MASTERPLAN_SAAS Step 3).
    Best-effort: any failure yields ``(False, None, None)``.
    """
    try:
        active_plan = get_active_masterplan_via_syscall(str(owner_user_id), db)
        if active_plan:
            # WCU accrues on every completion regardless of anchor date (it just sums
            # completed work + re-evaluates the phase gate); ETA needs an anchor date to
            # project against. Both are best-effort — a WCU hiccup never blocks completion.
            recalculate_wcu_via_syscall(active_plan["id"], str(owner_user_id), db)
            if active_plan.get("anchor_date"):
                projection = get_eta_via_syscall(active_plan["id"], str(owner_user_id), db)
                return True, active_plan.get("id"), projection
    except Exception as exc:
        logger.warning("Task completion ETA recalculation failed: %s", exc)
    return False, None, None


def orchestrate_task_completion(
    db: Session,
    name: str,
    user_id: str | uuid.UUID | None,
    *,
    defer_infinity: bool = False,
) -> dict:
    """Everything a completion sets off: memory, the ETA, the Infinity re-score, automations.

    `defer_infinity` skips the Infinity re-score, and only that. An agent run passes it
    (the `task.complete` tool): the run's completion hook re-scores once when the run
    ends (`handle_agent_run_completed`), and every syscall here counts against the run's
    100-syscall cap. With the re-score in each completion, the fifth `task.complete` of
    run 2e410537 (2026-12-20) was refused at 104 > 100. A run that fails before it ends
    gets no hook; the daily 07:00Z recalc scores its completions.
    """
    owner_user_id = _user_uuid(user_id)
    task = find_task(db, name, user_id=user_id)
    if not task or not owner_user_id:
        return {
            "memory_captured": False,
            "feedback_recorded": 0,
            "social_sync": False,
            "eta_recalculated": False,
            "masterplan_id": None,
            "masterplan_projection": None,
            "score_orchestrated": False,
            "next_action": None,
            "unlocked_tasks": [],
            "task_graph": {},
        }

    memory_captured = False
    feedback_recorded = 0
    social_sync = False
    unlocked_tasks = _unlock_downstream_tasks(db, task, user_id=user_id)
    automation_runs: list[dict[str, Any]] = []

    try:
        from AINDY.core.execution_signal_helper import queue_memory_capture
        # Task completion memory capture is routed through a MemoryCaptureEngine-backed helper.

        node = queue_memory_capture(
            db=db,
            user_id=str(owner_user_id),
            agent_namespace="user",
            event_type="task_completed",
            content=f"Task completed: {task.name} (time_spent: {task.time_spent:.0f}s)",
            source="task_service",
            tags=["task", "completion"],
            context={"time_spent_seconds": task.time_spent},
        )
        memory_captured = node is not None
    except Exception as exc:
        logger.warning("Task completion memory capture failed: %s", exc)

    try:
        from AINDY.db.dao.memory_node_dao import MemoryNodeDAO
        from AINDY.runtime.memory import MemoryOrchestrator

        orchestrator = MemoryOrchestrator(MemoryNodeDAO)
        memory_context = orchestrator.get_context(
            site="app.tasks.completion",  # FR-49 (2.25.0): names this recall in aindy_memory_recall_failures_total
            user_id=str(owner_user_id),
            query=task.name,
            task_type="analysis",
            db=db,
            max_tokens=400,
            metadata={
                "tags": ["decision", "task"],
                "node_type": "decision",
                "limit": 2,
            },
        )

        feedback_dao = MemoryNodeDAO(db)
        for memory_id in memory_context.ids:
            feedback_dao.record_feedback(
                node_id=memory_id,
                outcome="success",
                user_id=str(owner_user_id),
            )
            feedback_recorded += 1
    except Exception as exc:
        logger.warning("Task completion feedback failed: %s", exc)

    try:
        from AINDY.db.mongo_setup import MONGO_DB_NAME, require_mongo_client

        mongo = require_mongo_client("task_service")
        db_mongo = mongo[MONGO_DB_NAME]
        profiles = db_mongo["profiles"]
        # Only the task-completion velocity counter is written here. The analytics-
        # derived scores (infinity_score, execution_speed) are no longer duplicated
        # into the social profile — the social layer projects them read-through from
        # apps.analytics.public (SOCIAL-IDENTITY-1 metrics de-duplication).
        profiles.update_one(
            {"user_id": str(owner_user_id)},
            {
                "$inc": {"metrics_snapshot.execution_velocity": 1},
                "$set": {"updated_at": datetime.now(timezone.utc)},
            },
        )
        social_sync = True
    except Exception as exc:
        logger.warning("[Velocity Engine] Failed to sync with Social Layer: %s", exc)

    eta_recalculated, masterplan_id, masterplan_projection = _recalculate_active_masterplan_eta(
        db, owner_user_id
    )

    orchestration = {"next_action": None}
    if not defer_infinity:
        try:
            from AINDY.platform_layer.registry import get_job

            execute_infinity_orchestrator = get_job("analytics.infinity_execute")
            if execute_infinity_orchestrator is None:
                raise RuntimeError("analytics.infinity_execute job is not registered")

            orchestration = execute_infinity_orchestrator(
                user_id=owner_user_id,
                trigger_event="task_completion",
                db=db,
            )
        except Exception as exc:
            logger.warning("Task completion orchestration failed: %s", exc)

    try:
        current_task_automation = queue_task_automation(
            db=db,
            task=task,
            user_id=owner_user_id,
            reason="task_completed",
        )
        if current_task_automation:
            automation_runs.append(
                {
                    "task_id": task.id,
                    "task_name": task.name,
                    "automation_type": task.automation_type,
                    "dispatch": current_task_automation,
                }
            )
        for unlocked in unlocked_tasks:
            unlocked_task = get_task_by_id(db, unlocked["task_id"], owner_user_id)
            dispatch = queue_task_automation(
                db=db,
                task=unlocked_task,
                user_id=owner_user_id,
                reason="task_unlocked",
            )
            if dispatch:
                automation_runs.append(
                    {
                        "task_id": unlocked_task.id,
                        "task_name": unlocked_task.name,
                        "automation_type": unlocked_task.automation_type,
                        "dispatch": dispatch,
                    }
                )
    except Exception as exc:
        logger.warning("Task automation dispatch failed: %s", exc)

    task_graph = {}
    try:
        task_graph = get_task_graph_context(db, user_id=owner_user_id)
    except Exception as exc:
        logger.warning("Task graph refresh failed: %s", exc)

    return {
        "memory_captured": memory_captured,
        "feedback_recorded": feedback_recorded,
        "social_sync": social_sync,
        "eta_recalculated": eta_recalculated,
        "masterplan_id": masterplan_id,
        "masterplan_projection": masterplan_projection,
        "score_orchestrated": not defer_infinity,
        "score_deferred": defer_infinity,
        "next_action": orchestration["next_action"],
        "unlocked_tasks": unlocked_tasks,
        "automation_runs": automation_runs,
        "task_graph": task_graph,
    }


def execute_task_completion(
    db: Session,
    name: str,
    user_id: str | uuid.UUID | None,
    *,
    defer_infinity: bool = False,
) -> dict:
    from AINDY.runtime.flow_engine import execute_intent

    intent_data = {"workflow_type": "task_completion", "task_name": name}
    if defer_infinity:
        # The intent is the flow's initial state, and `task_orchestrate` hands its state to
        # `sys.v1.task.orchestrate`: this is how the flag reaches the orchestration.
        intent_data["defer_infinity"] = True
    return execute_intent(
        intent_data=intent_data,
        db=db,
        user_id=str(user_id) if user_id is not None else None,
    )


# ----------------------------
# Background / Recurrence Logic
# ----------------------------


def _check_reminders_once(log: logging.Logger | None = None, *, user_id=None):
    log = log or logger
    db = SessionLocal()
    try:
        now = datetime.now()
        q = db.query(Task)
        if user_id is not None:
            q = q.filter(Task.user_id == user_id)
        tasks = q.all()
        for t in tasks:
            if getattr(t, "reminder_time", None):
                if now >= t.reminder_time and t.status != "completed":
                    log.info("Reminder: Task '%s' is due soon!", t.name)
                    t.reminder_time = None
                    db.commit()
    except Exception as e:
        log.warning("[Reminder Error] %s", e)
    finally:
        db.close()


def _handle_recurrence_once(log: logging.Logger | None = None, *, user_id=None):
    log = log or logger
    db = SessionLocal()
    try:
        q = db.query(Task).filter(Task.status == "completed")
        if user_id is not None:
            q = q.filter(Task.user_id == user_id)
        tasks = q.all()
        _ = tasks
    except Exception as e:
        log.warning("[Recurrence Error] %s", e)
    finally:
        db.close()


def check_reminders():
    _check_reminders_once()


def handle_recurrence(user_id=None):
    """All users from the scheduled job; one user when a person asks (`POST /tasks/recurrence/check`)."""
    _handle_recurrence_once(user_id=user_id)


def is_background_leader() -> bool:
    """Return True if this instance currently holds the background task lease."""
    return _BACKGROUND_OWNER_ID is not None and _BACKGROUND_OWNER_ID == _get_instance_id()


def _heartbeat_lease_job() -> None:
    """
    APScheduler job — refresh the background task lease every 60 seconds.
    Registered in scheduler_service._register_system_jobs() on leader instances only.
    Logs a warning if the lease has been lost; never raises.
    """
    try:
        result = _refresh_background_lease()
        if not result:
            logger.warning(
                "[BackgroundTaskLease] Heartbeat: lease refresh failed — lease may have been lost."
            )
    except Exception as exc:  # pragma: no cover
        logger.warning("[BackgroundTaskLease] Heartbeat job raised unexpectedly: %s", exc)


def start_background_tasks(enable: bool = True, log: logging.Logger | None = None) -> bool:
    """
    Called from main.py lifespan on startup.

    Acquires the inter-instance DB lease so that only one process runs
    background jobs in multi-instance deployments.

    Returns:
        True  — lease acquired; caller should start APScheduler.
        False — lease unavailable or disabled; caller must NOT start APScheduler.
    """
    log = log or logger
    if not enable:
        log.info("Background task runner disabled by configuration.")
        return False

    if not _acquire_background_lease(log=log):
        log.warning("Background task runner not started (lease unavailable — another instance holds it).")
        return False

    log.info("Background tasks initialized via APScheduler (daemon threads eliminated).")
    return True


def stop_background_tasks(log: logging.Logger | None = None, timeout: float = 5.0) -> None:
    """
    Called from main.py lifespan on shutdown.
    Releases the inter-instance DB lease.
    APScheduler is shut down separately via scheduler_service.stop().
    """
    log = log or logger
    _release_background_lease(log=log)
    log.info("Background task lease released.")


def list_tasks(db: Session, user_id: str | uuid.UUID | None) -> list[Task]:
    """Return all tasks for a user, newest first."""
    return (
        db.query(Task)
        .filter(Task.user_id == user_id)
        .order_by(Task.id.desc())
        .all()
    )




# ── COGNITIVE_OPERATIONS_SPEC §4.2: the person (or the agent) records what comes after what ─────────────────────────
#
# Declared, never inferred. A dependency is hard: a task waits ("blocked") until the tasks before it are completed,
# which `start_task` and `complete_task` already enforce. A cycle is refused before anything is written.

def _owned_task_by_name(db: Session, owner_user_id: uuid.UUID, name: str) -> Task:
    task = db.query(Task).filter(Task.name == str(name), Task.user_id == owner_user_id).first()
    if task is None:
        raise LookupError(f"No task named {name!r}")
    return task


def _check_no_cycle(db: Session, owner_user_id: uuid.UUID, overrides: dict[int, list[int]]) -> None:
    """Refuse an order that would make a task wait on itself, checked on the proposed edges before anything is
    written. `overrides` maps a task id to its proposed dependency ids; every other task keeps its own."""
    graph: dict[int, list[int]] = {}
    for task in db.query(Task).filter(Task.user_id == owner_user_id).all():
        graph[int(task.id)] = overrides.get(int(task.id), _dependency_ids(task))
    for task_id, deps in overrides.items():
        graph[int(task_id)] = deps
    state: dict[int, int] = {}  # 1 visiting, 2 done

    def visit(node: int) -> bool:
        if state.get(node) == 1:
            return True
        if state.get(node) == 2:
            return False
        state[node] = 1
        if any(visit(dep) for dep in graph.get(node, []) if dep in graph):
            return True
        state[node] = 2
        return False

    if any(visit(node) for node in list(graph)):
        raise ValueError("that order would make a cycle: a task would wait on itself")


def _recompute_all(db: Session, owner_user_id: uuid.UUID, tasks: list[Task]) -> None:
    for task in tasks:
        _recompute_task_status(db, task, user_id=owner_user_id)


def dependency_view(db: Session, task: Task) -> dict[str, Any]:
    ids = [int(d["task_id"]) for d in (task.depends_on or []) if isinstance(d, dict) and d.get("task_id") is not None]
    names = dict(db.query(Task.id, Task.name).filter(Task.id.in_(ids)).all()) if ids else {}
    return {"task_name": task.name, "status": task.status, "after": [names.get(i) for i in ids if i in names]}


def set_task_dependencies(db: Session, *, user_id: Any, name: str, after: list[str]) -> dict[str, Any]:
    """Replace what a task waits on with the named tasks (an empty list clears it)."""
    owner = _user_uuid(user_id)
    task = _owned_task_by_name(db, owner, name)
    before = [_owned_task_by_name(db, owner, n) for n in dict.fromkeys(str(n) for n in (after or []))]
    if any(b.id == task.id for b in before):
        raise ValueError("a task cannot wait on itself")
    parent = [int(task.parent_task_id)] if task.parent_task_id is not None else []
    _check_no_cycle(db, owner, {int(task.id): [b.id for b in before] + parent})
    task.depends_on = [_serialize_dependency(b.id) for b in before]
    _recompute_all(db, owner, [task])
    db.commit()
    return dependency_view(db, task)


def sequence_tasks(db: Session, *, user_id: Any, names: list[str]) -> dict[str, Any]:
    """Order the named tasks: each waits on the one before it. Adds to what each already waits on."""
    owner = _user_uuid(user_id)
    ordered = list(dict.fromkeys(str(n) for n in (names or [])))
    if len(ordered) < 2:
        raise ValueError("name at least two tasks, in order")
    tasks = [_owned_task_by_name(db, owner, n) for n in ordered]
    overrides = {}
    for prev, task in zip(tasks, tasks[1:]):
        deps = _dependency_ids(task)
        overrides[int(task.id)] = deps if prev.id in deps else deps + [prev.id]
    _check_no_cycle(db, owner, overrides)
    for prev, task in zip(tasks, tasks[1:]):
        existing = [d for d in (task.depends_on or []) if isinstance(d, dict)]
        if not any(int(d.get("task_id") or 0) == prev.id for d in existing):
            task.depends_on = existing + [_serialize_dependency(prev.id)]
    _recompute_all(db, owner, tasks)
    db.commit()
    return {"sequenced": [dependency_view(db, t) for t in tasks]}
