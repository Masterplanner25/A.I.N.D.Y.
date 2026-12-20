"""GOALS_LAYER_SPEC §11.2 (owner, 2026-12-20): the person checks in an anchor goal nothing else measures.

Revenue reaches A.I.N.D.Y. only by hand (lead-finding parked, Freelance never used). A check-in is the amount earned or
lost since the last one; the goal's value is the sum. A goal with a cadence is due when nothing was recorded this week
or month, and the person is emailed once per due period. Nothing is manufactured: no check-in reads "no check-in yet".
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest

from apps.masterplan.services import goal_check_ins as ci
from apps.masterplan.services import goal_seeding as seeding
from apps.masterplan.services import goal_service as gs

pytestmark = pytest.mark.app_profile


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def _money(db, owner, cadence="monthly"):
    goal = gs.create_goal(db, user_id=owner, name="Financial Freedom", source="anchor", measure="anchor",
                          target_value=1_000_000, unit="USD", priority=0.9)
    if cadence:
        seeding.update_goal(db, owner, goal["id"], {"check_in_cadence": cadence})
    return goal["id"]


def test_check_ins_sum_into_the_goal_and_a_loss_is_negative(db_session, owner):
    gid = _money(db_session, owner)
    view = seeding.check_in_goal(db_session, owner, gid, amount=3000, note="client work")
    assert view["progress"] == 0.003 and view["measured"] is True
    view = seeding.check_in_goal(db_session, owner, gid, amount=-500)
    assert view["check_in"]["total"] == 2500 and view["check_in"]["count"] == 2
    assert view["progress"] == 0.0025
    assert [r["amount"] for r in view["check_in"]["recent"]][0] in (3000, -500)


def test_a_net_loss_reads_zero_not_unmeasured(db_session, owner):
    gid = _money(db_session, owner)
    view = seeding.check_in_goal(db_session, owner, gid, amount=-100)
    assert view["progress"] == 0.0 and view["measured"] is True


def test_no_check_in_yet_is_unmeasured_never_zero(db_session, owner):
    gid = _money(db_session, owner)
    view = seeding._view(db_session, seeding._owned(db_session, owner, gid))
    assert view["progress"] is None and view["measured"] is False
    assert view["check_in"]["cadence"] == "monthly" and view["check_in"]["due"] is True
    assert gs.measure_goal(db_session, seeding._owned(db_session, owner, gid))["reason"] == "no_check_in_yet"


def test_only_a_goal_measured_by_a_number_takes_check_ins(db_session, owner):
    declared = gs.create_goal(db_session, user_id=owner, name="Sustainable funding", measure="declared")
    with pytest.raises(ValueError):
        seeding.update_goal(db_session, owner, declared["id"], {"check_in_cadence": "monthly"})
    with pytest.raises(ValueError):
        seeding.check_in_goal(db_session, owner, declared["id"], amount=10)
    gid = _money(db_session, owner)
    with pytest.raises(ValueError):
        seeding.update_goal(db_session, owner, gid, {"check_in_cadence": "daily"})
    with pytest.raises(ValueError):
        seeding.check_in_goal(db_session, owner, gid, amount=10,
                              recorded_on=(date.today() + timedelta(days=2)).isoformat())
    with pytest.raises(LookupError):
        seeding.check_in_goal(db_session, str(uuid.uuid4()), gid, amount=10)  # someone else's goal


def test_turning_check_ins_off_keeps_what_was_recorded(db_session, owner):
    gid = _money(db_session, owner)
    seeding.check_in_goal(db_session, owner, gid, amount=100)
    view = seeding.update_goal(db_session, owner, gid, {"check_in_cadence": "none"})
    assert view["check_in"]["cadence"] is None and view["check_in"]["count"] == 1


def test_periods():
    assert ci.period_key("monthly", date(2026, 12, 20)) == "2026-12"
    assert ci.period_key("weekly", date(2026, 12, 20)) == "2026-W51"
    assert ci.period_start("weekly", date(2026, 12, 20)) == date(2026, 12, 14)  # Monday
    assert ci.period_start("monthly", date(2026, 12, 20)) == date(2026, 12, 1)


def test_the_reminder_goes_once_per_period_and_not_after_a_check_in(db_session, owner, monkeypatch):
    gid = _money(db_session, owner)
    monkeypatch.setattr(ci, "_recipient", lambda db, user_id: "owner@example.test")
    sent = []

    def send(**kw):
        sent.append(kw)
        return {"success": True}

    today = datetime.now(timezone.utc).date()
    ci.remind_due(db_session, send=send, today=today)
    ci.remind_due(db_session, send=send, today=today)  # same period: once
    mine = [m for m in sent if m["user_id"] == owner]
    assert len(mine) == 1 and mine[0]["subject"] == "Financial Freedom: your monthly check-in"
    assert "earn or lose" in mine[0]["body"] and "Goals panel" in mine[0]["body"]
    assert seeding._owned(db_session, owner, gid).check_in_reminded_for == ci.period_key("monthly", today)


def test_a_goal_checked_in_this_period_is_not_due(db_session, owner, monkeypatch):
    gid = _money(db_session, owner)
    seeding.check_in_goal(db_session, owner, gid, amount=50)
    goal = seeding._owned(db_session, owner, gid)
    assert ci.is_due(db_session, goal) is False
    monkeypatch.setattr(ci, "_recipient", lambda db, user_id: "owner@example.test")
    sent = []
    ci.remind_due(db_session, send=lambda **kw: sent.append(kw) or {"success": True})
    assert not [m for m in sent if m["user_id"] == owner]


def test_a_failed_send_is_recorded_and_not_retried_the_same_period(db_session, owner, monkeypatch):
    gid = _money(db_session, owner)
    monkeypatch.setattr(ci, "_recipient", lambda db, user_id: "owner@example.test")
    calls = []
    ci.remind_due(db_session, send=lambda **kw: calls.append(kw) or {"success": False, "error": "smtp down"})
    ci.remind_due(db_session, send=lambda **kw: calls.append(kw) or {"success": True})
    assert len([c for c in calls if c["user_id"] == owner]) == 1
    assert seeding._owned(db_session, owner, gid).check_in_reminded_for == ci.period_key(
        "monthly", datetime.now(timezone.utc).date())


def test_the_reminder_job_is_outward():
    from apps._shared.environment import is_outward

    assert is_outward(ci.scheduled_check_in_reminders)


def test_the_planner_line_says_the_user_checks_it_in():
    from apps.agent.agents.runtime_extensions import _goal_line

    line = _goal_line({"name": "Financial Freedom", "measure": "anchor", "progress": None, "target_value": 1_000_000,
                       "unit": "USD", "target_date": None,
                       "check_in": {"cadence": "monthly", "last_on": None, "due": True}})
    assert line == ("- Financial Freedom (target 1,000,000 USD; no measurement yet; "
                    "the user checks it in monthly, no check-in yet; due now)")
