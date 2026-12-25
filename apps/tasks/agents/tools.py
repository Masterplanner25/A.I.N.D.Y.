"""Task agent tool implementations."""

from __future__ import annotations

from AINDY.agents.tool_registry import register_tool

from apps._shared.tool_results import TOOL_RESULTS
from AINDY.agents.tool_syscalls import invoke_tool_syscall


def _dispatch_tool_syscall(syscall_name: str, args: dict, user_id: str, *, capability: str) -> dict:
    return invoke_tool_syscall(
        syscall_name,
        args,
        user_id=user_id,
        capability=capability,
    )


def register() -> None:
    register_tool(
        "task.create",
        result_schema=TOOL_RESULTS["task.create"],  # FR-48 (2.25.0): apps/_shared/tool_results.py
        risk="low",
        description=(
            "Create a new task in the user's task list. Always give estimated_hours: your own estimate of the "
            "effort in hours, from the task and the plan; it is recorded as yours, not the user's. "
            "Returns {task_id, name, status}."
        ),
        # FR-33 (runtime 2.20.0): the argument contract — see apps/arm/agents/tools.py.
        # `estimated_hours` carries no type on purpose: the dispatcher's "number" means
        # `float` only, and a planner writes `2` as readily as `2.0`.
        args_schema={
            # SELF_TRUST_CALIBRATION_SPEC decision 9 (2026-12-24): the agent estimates every task it creates.
            "required": ["task_name", "estimated_hours"],
            "properties": {
                "task_name": {"type": "string"},
                "priority": {"type": "string"},
                "due_date": {"type": "string", "description": "ISO date"},
                "estimated_hours": {"description": "hours"},
                "category": {"type": "string"},
                "masterplan_id": {"type": "string"},
                "phase_id": {"type": "string"},
                "strategy_id": {"type": "string"},
            },
        },
        capability="tool:task.create",
        required_capability="manage_tasks",
        category="task",
        egress_scope="internal",
    )(task_create)
    register_tool(
        "task.complete",
        risk="medium",
        description=(
            "Mark a task as complete by its exact name; a name that is not one of the user's tasks "
            "fails the step. Its result is a status report: "
            "do not reference its fields from a later step."
        ),
        args_schema={
            "required": ["task_name"],
            "properties": {"task_name": {"type": "string", "description": "the exact task name"}},
        },
        capability="tool:task.complete",
        required_capability="manage_tasks",
        category="task",
        egress_scope="internal",
    )(task_complete)

    register_tool(
        "task.delete",
        result_schema=TOOL_RESULTS["task.delete"],
        # High: a deletion cannot be undone, so the run waits for the owner's approval first.
        risk="high",
        description=(
            "Delete a task the user has decided not to do, by its exact name. Use this, not "
            "task.complete, when the user drops, cancels or deletes a task: task.complete records "
            "the work as done and the score counts it. A completed task cannot be deleted. "
            "Returns {deleted, task_name}."
        ),
        args_schema={
            "required": ["task_name"],
            "properties": {"task_name": {"type": "string", "description": "the exact task name"}},
        },
        capability="tool:task.delete",
        required_capability="manage_tasks",
        category="task",
        egress_scope="internal",
    )(task_delete)

    register_tool(
        "task.sequence",
        result_schema=TOOL_RESULTS["task.sequence"],
        risk="low",
        description=(
            "Put the user's existing tasks in order, by their exact names: each task waits on the one before "
            "it and is blocked until that one is completed. Use it when the user says what has to come "
            "first, or asks to sequence work; never guess an order they did not give. Adds to what a task "
            "already waits on. Returns {sequenced}: each task, its status, and what it now waits on."
        ),
        args_schema={
            "required": ["task_names"],
            "properties": {"task_names": {"type": "array", "description": "exact task names, first to last"}},
        },
        capability="tool:task.sequence",
        required_capability="manage_tasks",
        category="task",
        egress_scope="internal",
    )(task_sequence)


def task_sequence(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.task.sequence", args, user_id, capability="task.update")
    return {"sequenced": data.get("sequenced") or []}


def task_create(args: dict, user_id: str, db) -> dict:
    # The agent's estimate is the agent's (SELF_TRUST_CALIBRATION_SPEC §5.5), whatever the args say.
    data = _dispatch_tool_syscall("sys.v1.task.create", {**args, "estimate_source": "agent"}, user_id,
                                  capability="task.create")
    return {"task_id": data.get("task_id"), "name": data.get("task_name"), "status": data.get("status")}


def task_complete(args: dict, user_id: str, db) -> dict:
    # `defer_infinity`: the run's completion hook re-scores once at the end. Re-scoring in each
    # completion spent ~25 syscalls apiece and capped a run at four completions (104 > 100,
    # run 2e410537, 2026-12-20). See `orchestrate_task_completion`.
    payload = {**args, "defer_infinity": True}
    return _dispatch_tool_syscall("sys.v1.task.complete_full", payload, user_id, capability="task.complete_full")


def task_delete(args: dict, user_id: str, db) -> dict:
    data = _dispatch_tool_syscall("sys.v1.task.delete", args, user_id, capability="task.delete")
    return {"deleted": bool(data.get("deleted")), "task_name": data.get("task_name")}
