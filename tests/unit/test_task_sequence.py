"""COGNITIVE_OPERATIONS_SPEC §4.2 (owner, 2026-12-23): what comes after what, declared.

The task graph, its critical path and the ETA's use of it were built and fed nothing: none of the owner's 41 tasks
had a dependency and nothing could record one. Now the person sets what a task waits on (`POST
/apps/tasks/dependencies`) and the agent orders tasks by name (`task.sequence`). A dependency is hard: the task is
blocked until the ones before it are completed. A cycle is refused before anything is written.
"""
from __future__ import annotations

import uuid

import pytest

from apps.tasks.models import Task
from apps.tasks.services import task_service as ts

pytestmark = pytest.mark.app_profile


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def _make(db, owner, *names):
    return [ts.create_task(db, name=n, user_id=owner) for n in names]


def _get(db, owner, name):
    return db.query(Task).filter(Task.name == name, Task.user_id == uuid.UUID(owner)).first()


def test_sequencing_chains_the_tasks_and_blocks_the_later_ones(db_session, owner):
    _make(db_session, owner, "Draft", "Edit", "Publish")
    out = ts.sequence_tasks(db_session, user_id=owner, names=["Draft", "Edit", "Publish"])
    views = {v["task_name"]: v for v in out["sequenced"]}
    assert views["Draft"]["after"] == [] and views["Edit"]["after"] == ["Draft"] and views["Publish"]["after"] == ["Edit"]
    assert _get(db_session, owner, "Draft").status == "pending"
    assert _get(db_session, owner, "Edit").status == "blocked"
    assert _get(db_session, owner, "Publish").status == "blocked"


def test_sequencing_adds_and_never_duplicates(db_session, owner):
    _make(db_session, owner, "A", "B", "C")
    ts.sequence_tasks(db_session, user_id=owner, names=["A", "C"])
    ts.sequence_tasks(db_session, user_id=owner, names=["B", "C"])
    ts.sequence_tasks(db_session, user_id=owner, names=["B", "C"])
    assert sorted(ts.dependency_view(db_session, _get(db_session, owner, "C"))["after"]) == ["A", "B"]


def test_a_cycle_is_refused_and_nothing_is_written(db_session, owner):
    _make(db_session, owner, "X", "Y")
    ts.sequence_tasks(db_session, user_id=owner, names=["X", "Y"])
    with pytest.raises(ValueError, match="cycle"):
        ts.sequence_tasks(db_session, user_id=owner, names=["Y", "X"])
    assert ts.dependency_view(db_session, _get(db_session, owner, "X"))["after"] == []


def test_refusals(db_session, owner):
    _make(db_session, owner, "Solo")
    with pytest.raises(ValueError):
        ts.sequence_tasks(db_session, user_id=owner, names=["Solo"])
    with pytest.raises(LookupError):
        ts.sequence_tasks(db_session, user_id=owner, names=["Solo", "Missing"])
    with pytest.raises(ValueError, match="itself"):
        ts.set_task_dependencies(db_session, user_id=owner, name="Solo", after=["Solo"])
    other = str(uuid.uuid4())
    _make(db_session, other, "Theirs")
    with pytest.raises(LookupError):  # another person's task is not found, not linked
        ts.set_task_dependencies(db_session, user_id=owner, name="Solo", after=["Theirs"])


def test_setting_replaces_and_clearing_unblocks(db_session, owner):
    _make(db_session, owner, "First", "Second", "Then")
    ts.set_task_dependencies(db_session, user_id=owner, name="Then", after=["First", "Second"])
    assert _get(db_session, owner, "Then").status == "blocked"
    view = ts.set_task_dependencies(db_session, user_id=owner, name="Then", after=[])
    assert view["after"] == [] and _get(db_session, owner, "Then").status == "pending"


def test_the_graph_now_has_a_critical_path(db_session, owner):
    tasks = _make(db_session, owner, "P1", "P2", "P3")
    ts.sequence_tasks(db_session, user_id=owner, names=["P1", "P2", "P3"])
    graph = ts.build_task_graph(db_session.query(Task).filter(Task.user_id == uuid.UUID(owner)).all())
    assert graph["critical_weight"][tasks[0].id] == 3
    assert graph["ready"] == [tasks[0].id]


def test_the_agent_tool_result(monkeypatch):
    import apps.tasks.agents.tools as tools

    monkeypatch.setattr(tools, "_dispatch_tool_syscall",
                        lambda name, args, uid, capability: {"sequenced": [{"task_name": "A", "after": []}]})
    assert tools.task_sequence({"task_names": ["A", "B"]}, "u", None) == {"sequenced": [{"task_name": "A", "after": []}]}


def _as(app, uid):
    from AINDY.services.auth_service import get_current_user

    app.dependency_overrides[get_current_user] = lambda: {"sub": uid, "is_admin": False}


def test_the_route_sets_and_refuses(app, client, mock_db, owner):
    _make(mock_db, owner, "R1", "R2")
    _as(app, owner)
    response = client.post("/apps/tasks/dependencies", json={"name": "R2", "after": ["R1"]})
    assert response.status_code == 200, response.text[:300]
    body = response.json()
    body = body.get("data", body)
    assert body["after"] == ["R1"]
    assert client.post("/apps/tasks/dependencies", json={"name": "Nope", "after": []}).status_code == 404


def test_the_route_refuses_a_cycle(app, client, mock_db, owner):
    # The first link through the service: a test client request's write is not visible to the next request here.
    _make(mock_db, owner, "C1", "C2")
    ts.set_task_dependencies(mock_db, user_id=owner, name="C2", after=["C1"])
    _as(app, owner)
    assert client.post("/apps/tasks/dependencies", json={"name": "C1", "after": ["C2"]}).status_code == 422
