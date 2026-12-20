"""The agent's task tools fit a run's syscall budget, and dropping a task is a delete.

Run 2e410537 (2026-12-20): the owner asked the agent to delete 15 tasks they had decided not to
do. With no delete tool, the planner used `task.complete` 15 times, and the fifth was refused
(`RESOURCE_LIMIT_EXCEEDED ... syscall_count limit (104 > 100)`). Each completion re-scored
Infinity inside the run, which the run's completion hook does once at the end anyway. So
`task.complete` now defers the re-score, and `task.delete` exists, refusing completed tasks.
"""
from __future__ import annotations

import uuid

import pytest

from tests.unit.test_task_execution_unit_persistence import _flow_ctx, own_session_db  # noqa: F401

pytestmark = pytest.mark.app_profile


# ── the flag's path: tool -> complete_full -> intent -> orchestrate ────────────


def test_task_complete_tool_asks_to_defer_the_rescore(monkeypatch):
    import apps.tasks.agents.tools as tools

    sent = {}
    monkeypatch.setattr(tools, "_dispatch_tool_syscall", lambda name, payload, *a, **k: sent.update(name=name, payload=payload) or {})
    tools.task_complete({"task_name": "t"}, "u-1", None)
    assert sent["name"] == "sys.v1.task.complete_full"
    assert sent["payload"] == {"task_name": "t", "defer_infinity": True}


def test_complete_full_and_orchestrate_handlers_pass_the_flag(monkeypatch):
    import apps.tasks.services.task_service as ts
    from apps.tasks.syscalls import syscall_handlers as h

    seen = []
    monkeypatch.setattr(ts, "execute_task_completion", lambda **kw: seen.append(("complete", kw["defer_infinity"])) or {})
    monkeypatch.setattr(ts, "orchestrate_task_completion", lambda **kw: seen.append(("orchestrate", kw["defer_infinity"])) or {})
    monkeypatch.setattr(ts, "find_task", lambda db, name, user_id: object())
    user_id = str(uuid.uuid4())
    db = object()
    ctx = _flow_ctx(user_id, "task.complete_full")
    ctx.metadata["_db"] = db
    h._handle_task_complete_full({"task_name": "t", "defer_infinity": True}, ctx)
    h._handle_task_complete_full({"task_name": "t"}, ctx)
    h._handle_task_orchestrate({"task_name": "t", "defer_infinity": True}, ctx)
    h._handle_task_orchestrate({"task_name": "t"}, ctx)
    assert seen == [("complete", True), ("complete", False), ("orchestrate", True), ("orchestrate", False)]


def test_the_flag_rides_the_intent_into_the_flow_state(monkeypatch):
    import AINDY.runtime.flow_engine as fe
    import apps.tasks.services.task_service as ts

    intents = []
    monkeypatch.setattr(fe, "execute_intent", lambda intent_data, db, user_id: intents.append(intent_data) or {})
    ts.execute_task_completion(None, "t", "u-1", defer_infinity=True)
    ts.execute_task_completion(None, "t", "u-1")
    assert intents[0] == {"workflow_type": "task_completion", "task_name": "t", "defer_infinity": True}
    # Without the flag the intent is exactly what it always was: a person's completion re-scores.
    assert intents[1] == {"workflow_type": "task_completion", "task_name": "t"}


# ── what deferring skips, and only that ────────────────────────────────────────


def _completed_task(user_id: str, name: str) -> None:
    from apps.tasks.syscalls.syscall_handlers import _handle_task_complete, _handle_task_create

    _handle_task_create({"task_name": name}, _flow_ctx(user_id, "task.create"))
    _handle_task_complete({"task_name": name}, _flow_ctx(user_id, "task.complete"))


def test_deferring_skips_the_infinity_rescore_and_nothing_else(own_session_db, monkeypatch):  # noqa: F811
    import AINDY.platform_layer.registry as registry
    import apps.tasks.services.task_service as ts

    user_id = str(uuid.uuid4())
    _completed_task(user_id, "deferred")
    jobs = []
    real_get_job = registry.get_job
    monkeypatch.setattr(registry, "get_job", lambda name: jobs.append(name) or real_get_job(name))
    eta = []
    monkeypatch.setattr(ts, "_recalculate_active_masterplan_eta", lambda db, uid: eta.append(uid) or (False, None, None))

    with own_session_db() as db:
        result = ts.orchestrate_task_completion(db, "deferred", user_id, defer_infinity=True)

    assert "analytics.infinity_execute" not in jobs
    assert result["score_orchestrated"] is False
    assert result["score_deferred"] is True
    assert result["next_action"] is None
    assert eta, "the ETA recalc is not the re-score; it still runs"


def test_completing_an_unknown_name_is_an_error(own_session_db, monkeypatch):  # noqa: F811
    """Run 2e410537 "completed" a task that did not exist: `complete_task` reports a missing name
    inside a success. The syscall behind the tool now refuses it, before any flow runs."""
    import apps.tasks.services.task_service as ts
    from apps.tasks.syscalls.syscall_handlers import _handle_task_complete_full

    ran = []
    monkeypatch.setattr(ts, "execute_task_completion", lambda **kw: ran.append(kw) or {})
    with pytest.raises(ValueError, match="No task named"):
        _handle_task_complete_full({"task_name": "never existed"}, _flow_ctx(str(uuid.uuid4()), "task.complete_full"))
    assert not ran


def test_completing_another_users_task_is_an_error(own_session_db):  # noqa: F811
    from apps.tasks.syscalls.syscall_handlers import _handle_task_complete_full, _handle_task_create

    _handle_task_create({"task_name": "theirs-c"}, _flow_ctx(str(uuid.uuid4()), "task.create"))
    with pytest.raises(ValueError, match="No task named"):
        _handle_task_complete_full({"task_name": "theirs-c"}, _flow_ctx(str(uuid.uuid4()), "task.complete_full"))


# ── task.delete ────────────────────────────────────────────────────────────────


def _delete(user_id: str, name: str) -> dict:
    from apps.tasks.syscalls.syscall_handlers import _handle_task_delete

    return _handle_task_delete({"task_name": name}, _flow_ctx(user_id, "task.delete"))


def _task_exists(factory, user_id: str, name: str) -> bool:
    from apps.tasks.models import Task

    with factory() as reader:
        return reader.query(Task).filter(Task.name == name, Task.user_id == uuid.UUID(user_id)).first() is not None


def test_delete_removes_an_open_task(own_session_db):  # noqa: F811
    from apps.tasks.syscalls.syscall_handlers import _handle_task_create

    user_id = str(uuid.uuid4())
    _handle_task_create({"task_name": "dropped"}, _flow_ctx(user_id, "task.create"))
    assert _delete(user_id, "dropped") == {"deleted": True, "task_name": "dropped"}
    assert not _task_exists(own_session_db, user_id, "dropped"), "the delete was not committed"


def test_delete_refuses_a_completed_task(own_session_db):  # noqa: F811
    user_id = str(uuid.uuid4())
    _completed_task(user_id, "done")
    with pytest.raises(ValueError, match="completed"):
        _delete(user_id, "done")
    assert _task_exists(own_session_db, user_id, "done")


def test_delete_of_an_unknown_name_is_an_error(own_session_db):  # noqa: F811
    with pytest.raises(ValueError, match="No task named"):
        _delete(str(uuid.uuid4()), "nothing")


def test_delete_cannot_reach_another_users_task(own_session_db):  # noqa: F811
    from apps.tasks.syscalls.syscall_handlers import _handle_task_create

    owner = str(uuid.uuid4())
    _handle_task_create({"task_name": "theirs"}, _flow_ctx(owner, "task.create"))
    with pytest.raises(ValueError, match="No task named"):
        _delete(str(uuid.uuid4()), "theirs")
    assert _task_exists(own_session_db, owner, "theirs")


def test_task_delete_is_a_high_risk_tool():
    """High risk: a deletion cannot be undone, so the run waits for the owner's approval."""
    from tests.unit.test_agent_tool_return_shapes import _app_tools

    entry = _app_tools()["task.delete"]
    assert entry["risk"] == "high"
