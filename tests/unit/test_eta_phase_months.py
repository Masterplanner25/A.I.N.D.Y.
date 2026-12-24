"""COGNITIVE_OPERATIONS_SPEC §4.1 (owner, 2026-12-23): the ETA reads the phases' declared months.

Before, the phases entered the ETA only as a chain of five task-sized steps. The owner's five-year plan, with 16 open
tasks, projected 2027-01-17, "1,444 days ahead" at high confidence, and the pace proposal offered that date. Now a
plan with phases ends when its current phase ends (the later of its window and its own work, never before today)
plus the declared months of the later phases.
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest

from apps.masterplan.masterplan import MasterPlan
from apps.masterplan.services import eta_service
from apps.masterplan.services.strategy_layer_seed import seed_strategy_layer
from apps.masterplan.strategy_layer import PHASE_ACTIVE, PHASE_COMPLETE, PlanPhase

pytestmark = pytest.mark.app_profile

DAYS = 30.4375
STRUCTURE = {"phases": [{"name": f"P{i}", "duration_months": 12} for i in range(1, 6)]}


@pytest.fixture
def user():
    return uuid.uuid4()


def _plan(db, user, start: datetime, structure=STRUCTURE):
    row = MasterPlan(start_date=start, duration_years=5.0, target_date=start + timedelta(days=5 * 365),
                     anchor_date=start + timedelta(days=5 * 365), user_id=user, status="locked",
                     structure_json=structure)
    db.add(row)
    db.commit()
    db.refresh(row)
    seed_strategy_layer(db, masterplan_id=row.id)
    return row


def _tasks(plan_id, n_open, hours=4.0, phase_id=None):
    return {"nodes": {i: {"task_id": i, "status": "pending", "masterplan_id": plan_id, "duration": hours,
                          "phase_id": phase_id} for i in range(1, n_open + 1)},
            "critical_weight": {}, "critical_duration": {}, "ready": list(range(1, n_open + 1)), "blocked": []}


def _run(db, plan, monkeypatch, graph, completed_in_window=10):
    monkeypatch.setattr(eta_service, "_graph_context", lambda db_, uid: graph)
    monkeypatch.setattr(eta_service, "_count_tasks_completed_since", lambda db_, **kw: completed_in_window)
    return eta_service.calculate_eta(db, plan.id, str(plan.user_id))


def test_the_owners_shape_projects_to_the_end_of_the_phases_not_three_weeks_out(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    plan = _plan(db_session, user, start=now - timedelta(days=100))  # first phase about 8 months from its end
    result = _run(db_session, plan, monkeypatch, _tasks(plan.id, 16))
    expected = (plan.start_date + timedelta(days=5 * 12 * DAYS)).date()
    assert result["projection_basis"] == "phases"
    assert abs((date.fromisoformat(result["projected_completion_date"]) - expected).days) <= 1
    assert result["later_phases"] == 4
    assert abs(result["days_ahead_behind"]) < 10  # on schedule, not 1,444 days ahead


def test_work_that_outruns_the_window_pushes_the_end_out(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    plan = _plan(db_session, user, start=now - timedelta(days=360))  # first window ends in about 5 days
    # 400 open hours at 10 tasks/14 days x 4 h: far more than 5 days of work
    result = _run(db_session, plan, monkeypatch, _tasks(plan.id, 100))
    window_end = plan.start_date + timedelta(days=12 * DAYS)
    floor = (window_end + timedelta(days=48 * DAYS)).date()
    assert date.fromisoformat(result["projected_completion_date"]) > floor + timedelta(days=30)
    assert result["days_ahead_behind"] < 0


def test_only_the_current_phases_work_counts(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    plan = _plan(db_session, user, start=now - timedelta(days=360))
    later = db_session.query(PlanPhase).filter(PlanPhase.masterplan_id == plan.id).order_by(PlanPhase.ordinal).all()[2]
    # The same 100 tasks, all scheduled in a later phase: they do not extend the current phase.
    result = _run(db_session, plan, monkeypatch, _tasks(plan.id, 100, phase_id=later.id))
    expected = (plan.start_date + timedelta(days=60 * DAYS)).date()
    assert abs((date.fromisoformat(result["projected_completion_date"]) - expected).days) <= 1


def test_a_started_phase_runs_from_when_it_started_and_completed_ones_drop_out(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc)
    plan = _plan(db_session, user, start=(now - timedelta(days=400)).replace(tzinfo=None))
    rows = db_session.query(PlanPhase).filter(PlanPhase.masterplan_id == plan.id).order_by(PlanPhase.ordinal).all()
    rows[0].status = PHASE_COMPLETE
    rows[1].status = PHASE_ACTIVE
    rows[1].started_at = now - timedelta(days=10)  # closed the first phase early, started the second 10 days ago
    db_session.commit()
    result = _run(db_session, plan, monkeypatch, _tasks(plan.id, 2))
    expected = (now + timedelta(days=-10 + 12 * DAYS + 36 * DAYS)).date()
    assert abs((date.fromisoformat(result["projected_completion_date"]) - expected).days) <= 1
    assert result["later_phases"] == 3


def test_a_window_already_past_ends_no_earlier_than_today(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc)
    plan = _plan(db_session, user, start=(now - timedelta(days=500)).replace(tzinfo=None))  # first window long past
    result = _run(db_session, plan, monkeypatch, _tasks(plan.id, 0))
    expected = (now + timedelta(days=48 * DAYS)).date()
    assert abs((date.fromisoformat(result["projected_completion_date"]) - expected).days) <= 1


def test_no_recent_pace_still_projects_from_the_schedule_with_no_confidence(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    plan = _plan(db_session, user, start=now - timedelta(days=100))
    result = _run(db_session, plan, monkeypatch, _tasks(plan.id, 5), completed_in_window=0)
    assert result["projection_basis"] == "phases" and result["eta_confidence"] == "insufficient_data"
    assert result["projected_completion_date"] is not None


def test_a_phase_without_a_length_leaves_the_projection_task_based(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    structure = {"phases": [{"name": "A", "duration_months": 12}, {"name": "B"}]}
    plan = _plan(db_session, user, start=now - timedelta(days=100), structure=structure)
    result = _run(db_session, plan, monkeypatch, _tasks(plan.id, 16))
    assert result["projection_basis"] != "phases" and result["current_phase_end"] is None


def test_a_plan_without_phases_is_unchanged(db_session, user, monkeypatch):
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    row = MasterPlan(start_date=now, duration_years=5.0, target_date=now + timedelta(days=1825),
                     anchor_date=now + timedelta(days=1825), user_id=user, status="locked", structure_json={})
    db_session.add(row)
    db_session.commit()
    result = _run(db_session, row, monkeypatch, _tasks(row.id, 16))
    assert result["projection_basis"] in ("duration", "cascade") and result["later_phases"] is None
