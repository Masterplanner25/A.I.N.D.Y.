"""SELF_TRUST_CALIBRATION_SPEC phases A and B (decisions taken by the owner, 2026-12-24).

Every estimate says who made it: the person's (`estimate_source = "person"`) or the agent's (kept in
`agent_estimate_hours`, never overwritten). The person is asked for their own when the timer first starts on a task
with none of theirs. Two track records, never merged, a sentence each from 10 timed tasks, over the last 20; and which
was closer where both estimated. Never a score.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

import pytest

from apps.tasks.models import Task
from apps.tasks.services import task_service as ts
from apps.tasks.services import track_record as tr

pytestmark = pytest.mark.app_profile


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def _get(db, owner, name):
    return db.query(Task).filter(Task.name == name, Task.user_id == uuid.UUID(owner)).first()


def _done(db, owner, name, *, estimate=None, source=None, agent=None, seconds=3600.0):
    """A completed, timed task, made directly: the record reads the columns, not the path that set them."""
    task = Task(name=name, user_id=uuid.UUID(owner), status="completed", time_spent=seconds,
                duration=estimate or 0.0, estimate_source=source, agent_estimate_hours=agent)
    db.add(task)
    db.commit()
    return task


# ── Phase A: who estimated ──────────────────────────────────────────────────────────────────────────────────────────

def test_an_estimate_from_the_form_is_the_persons(db_session, owner):
    ts.create_task(db_session, name="Mine", user_id=owner, duration=2)
    ts.create_task(db_session, name="Unestimated", user_id=owner)
    mine, none = _get(db_session, owner, "Mine"), _get(db_session, owner, "Unestimated")
    assert (mine.estimate_source, mine.agent_estimate_hours) == ("person", None)
    assert (none.estimate_source, none.duration) == (None, 0.0)


def test_an_agents_estimate_is_the_agents_and_is_kept(db_session, owner):
    ts.create_task(db_session, name="Theirs", user_id=owner, duration=3, estimate_source="agent")
    task = _get(db_session, owner, "Theirs")
    assert (task.estimate_source, task.agent_estimate_hours, task.duration) == ("agent", 3.0, 3.0)

    ts.start_task(db_session, "Theirs", user_id=owner, estimated_hours=5)
    task = _get(db_session, owner, "Theirs")
    # The person's own becomes the working estimate; the agent's figure stays.
    assert (task.estimate_source, task.duration, task.agent_estimate_hours) == ("person", 5.0, 3.0)


def test_an_estimate_at_start_is_taken_only_before_any_work(db_session, owner):
    ts.create_task(db_session, name="Mine", user_id=owner, duration=2)
    ts.start_task(db_session, "Mine", user_id=owner, estimated_hours=9)
    assert _get(db_session, owner, "Mine").duration == 2.0  # already the person's

    ts.create_task(db_session, name="Late", user_id=owner, duration=1, estimate_source="agent")
    late = _get(db_session, owner, "Late")
    late.time_spent = 600
    db_session.commit()
    ts.start_task(db_session, "Late", user_id=owner, estimated_hours=4)
    late = _get(db_session, owner, "Late")
    assert (late.estimate_source, late.duration) == ("agent", 1.0)  # a report after work is not a declaration


def test_the_agent_must_estimate_and_its_estimate_is_marked_as_its_own(monkeypatch):
    from AINDY.agents.tool_registry import TOOL_REGISTRY
    from apps.tasks.agents import tools

    sent = {}
    monkeypatch.setattr(tools, "_dispatch_tool_syscall",
                        lambda name, args, user_id, capability: sent.update(args) or {"task_id": "1"})
    tools.task_create({"task_name": "X", "estimated_hours": 2, "estimate_source": "person"}, "u", None)
    assert sent["estimate_source"] == "agent"
    tools.register()  # a dict write; harmless if the app profile already booted
    assert "estimated_hours" in TOOL_REGISTRY["task.create"]["args_schema"]["required"]


def test_accepted_agent_proposals_carry_the_agents_estimates(monkeypatch):
    from apps.masterplan.services import plan_refine

    sent = {}
    monkeypatch.setattr(plan_refine, "_task_call", lambda db, name, payload, user_id, cap: sent.update(payload) or {})
    strategy = type("S", (), {"id": "st", "phase_id": "ph"})()
    plan_refine._create_task(None, 1, strategy, {"name": "Do it", "estimated_hours": 2}, "u", "agent")
    assert sent["estimate_source"] == "agent"
    sent.clear()
    plan_refine._create_task(None, 1, strategy, {"name": "Do it", "estimated_hours": 2}, "u")
    assert "estimate_source" not in sent


# ── Phase B: the record ─────────────────────────────────────────────────────────────────────────────────────────────

def test_seconds_and_hours_meet_once(db_session, owner):
    """The unit trap (§5.1): 7,200 seconds against a 4-hour estimate is 0.5, not 1,800."""
    for i in range(10):
        _done(db_session, owner, f"T{i}", estimate=4, source="person", seconds=7200)
    record = tr.effort(db_session, owner)["person"]
    assert record["median"] == 0.5 and record["shown"]


def test_below_ten_it_only_counts(db_session, owner):
    for i in range(4):
        _done(db_session, owner, f"T{i}", estimate=2, source="person")
    record = tr.effort(db_session, owner)
    assert record["person"]["shown"] is False and record["person"]["median"] is None
    assert record["person"]["sentence"] == "4 of 10 timed tasks with your estimate needed before this says anything."
    assert tr.planner_context(db_session, owner) == {"block": ""}


def test_the_two_records_are_never_merged(db_session, owner):
    for i in range(10):
        _done(db_session, owner, f"P{i}", estimate=2, source="person", seconds=3600)  # 0.5x
        _done(db_session, owner, f"A{i}", estimate=1, source="agent", agent=1, seconds=7200)  # 2.0x
    record = tr.effort(db_session, owner)
    assert record["person"]["median"] == 0.5 and record["person"]["pairs"] == 10
    assert record["agent"]["median"] == 2.0 and record["agent"]["pairs"] == 10
    assert record["person"]["sentence"].startswith("Your estimates: tasks took about 0.5× what you estimated")
    assert record["agent"]["sentence"].startswith("The agent's estimates: tasks took about 2.0× what it estimated")


def test_the_window_is_the_last_twenty(db_session, owner):
    for i in range(25):
        _done(db_session, owner, f"T{i}", estimate=1, source="person", seconds=3600)
    assert tr.effort(db_session, owner)["person"]["pairs"] == 20


def test_which_was_closer_where_both_estimated(db_session, owner):
    for i in range(7):  # yours closer: 1h actual, you said 1, the agent 3
        _done(db_session, owner, f"Y{i}", estimate=1, source="person", agent=3, seconds=3600)
    for i in range(3):  # the agent's closer
        _done(db_session, owner, f"G{i}", estimate=4, source="person", agent=1, seconds=3600)
    closer = tr.effort(db_session, owner)["closer"]
    assert (closer["pairs"], closer["yours"], closer["agent"], closer["shown"]) == (10, 7, 3, True)
    assert closer["sentence"] == "Where you both estimated, yours was closer on 7 of the last 10 and the agent's on 3."


def test_the_planner_lines_appear_once_a_record_shows(db_session, owner):
    for i in range(10):
        _done(db_session, owner, f"P{i}", estimate=2, source="person", seconds=3600)
    block = tr.planner_context(db_session, owner)["block"]
    assert block.startswith("TRACK RECORD") and "The user's own estimates have run about 0.5×" in block
    assert "Your estimated_hours" not in block  # the agent has no record yet


def test_the_route(app, client, mock_db, owner):
    from AINDY.services.auth_service import get_current_user

    _done(mock_db, owner, "R1", estimate=2, source="person")
    app.dependency_overrides[get_current_user] = lambda: {"sub": owner, "is_admin": False}
    response = client.get("/apps/tasks/track-record")
    assert response.status_code == 200, response.text[:300]
    body = response.json()
    body = body.get("data", body) if "person" not in body else body
    assert body["person"]["pairs"] == 1 and body["person"]["needed"] == 10


# ── Decision 7: never the score ─────────────────────────────────────────────────────────────────────────────────────

ALLOWED = {
    "apps/tasks/models.py",
    "apps/tasks/services/track_record.py",
    "apps/tasks/services/task_service.py",
    "apps/tasks/routes/task_router.py",
    "apps/tasks/syscalls/syscall_handlers.py",
    "apps/tasks/agents/tools.py",
    "apps/tasks/bootstrap.py",
    "apps/masterplan/services/plan_refine.py",
    "apps/agent/agents/runtime_extensions.py",
}
_READS = re.compile(r"\btrack_record\b|\bestimate_source\b|\bagent_estimate_hours\b")


def test_nothing_that_scores_reads_the_track_record():
    root = Path(__file__).resolve().parents[2]
    readers = {p.relative_to(root).as_posix() for p in (root / "apps").rglob("*.py")
               if _READS.search(p.read_text(encoding="utf-8"))}
    assert readers <= ALLOWED, f"the track record is read outside the allowed modules: {sorted(readers - ALLOWED)}"
