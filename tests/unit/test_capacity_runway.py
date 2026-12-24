"""CAPACITY_AND_RUNWAY_SPEC phase 1 (decisions taken by the owner, 2026-12-23).

The person declares what they can spend and what goes out each month; runway is the ratio, derived on read and never
stored. Readings are append-only, a stale one is flagged and never decayed, and nothing that scores reads them (§5.5).
"""
from __future__ import annotations

import re
import uuid
from datetime import date, timedelta
from pathlib import Path

import pytest

from apps.masterplan.services import capacity as cap

pytestmark = pytest.mark.app_profile

TODAY = date(2026, 12, 23)


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def test_runway_is_balance_over_outgoings_and_none_without_outgoings():
    assert cap.runway_months(21000, 3000) == 7.0
    assert cap.runway_months(1000, 0) is None


def test_no_reading_is_no_runway_never_zero(db_session, owner):
    view = cap.overview(db_session, owner, TODAY)
    assert view["current"] == [] and view["count"] == 0


def test_readings_append_and_the_latest_carries_its_trend(db_session, owner):
    cap.record(db_session, owner, liquid_balance=30000, monthly_burn=3000, as_of="2026-10-01", today=TODAY)
    cap.record(db_session, owner, liquid_balance=24000, monthly_burn=3000, as_of="2026-11-01", today=TODAY)
    view = cap.record(db_session, owner, liquid_balance=21000, monthly_burn=3000, note="post-payday", today=TODAY)
    assert view["count"] == 3
    [current] = view["current"]
    assert current["runway_months"] == 7.0 and current["scope"] == "combined" and current["currency"] == "USD"
    assert current["trend"] == [10.0, 8.0, 7.0]
    assert current["staleness_days"] == 0 and current["stale"] is False


def test_a_stale_reading_is_flagged_and_its_runway_unchanged(db_session, owner):
    old = TODAY - timedelta(days=cap.STALE_AFTER_DAYS + 3)
    view = cap.record(db_session, owner, liquid_balance=9000, monthly_burn=3000, as_of=old, today=TODAY)
    [current] = view["current"]
    assert current["stale"] is True and current["runway_months"] == 3.0


def test_each_scope_has_its_own_latest(db_session, owner):
    cap.record(db_session, owner, liquid_balance=10000, monthly_burn=2000, scope="personal", today=TODAY)
    view = cap.record(db_session, owner, liquid_balance=50000, monthly_burn=5000, scope="business", today=TODAY)
    assert {c["scope"]: c["runway_months"] for c in view["current"]} == {"personal": 5.0, "business": 10.0}


@pytest.mark.parametrize("kwargs", [
    {"liquid_balance": -1, "monthly_burn": 100},
    {"liquid_balance": 100, "monthly_burn": float("nan")},
    {"liquid_balance": 100, "monthly_burn": 100, "scope": "family"},
    {"liquid_balance": 100, "monthly_burn": 100, "currency": "dollars"},
    {"liquid_balance": 100, "monthly_burn": 100, "as_of": "2027-01-05"},
])
def test_refusals(db_session, owner, kwargs):
    with pytest.raises(ValueError):
        cap.record(db_session, owner, today=TODAY, **kwargs)


def test_a_reading_is_deleted_only_by_its_owner(db_session, owner):
    view = cap.record(db_session, owner, liquid_balance=100, monthly_burn=10, today=TODAY)
    rid = view["recent"][0]["id"]
    with pytest.raises(LookupError):
        cap.delete(db_session, str(uuid.uuid4()), rid, TODAY)
    with pytest.raises(LookupError):
        cap.delete(db_session, owner, "not-a-uuid", TODAY)
    assert cap.delete(db_session, owner, rid, TODAY)["count"] == 0


# ── §5.5: capacity is feasibility, never achievement ────────────────────────────────────────────────────────────────
#
# Only these modules may read capacity. Phase 2 (the pace and phase-advance evidence) adds to this list deliberately;
# a scoring, ranking or goal-measuring module never does.
ALLOWED = {
    "apps/masterplan/capacity.py",
    "apps/masterplan/models.py",
    "apps/masterplan/services/capacity.py",
    "apps/masterplan/routes/capacity_router.py",
    # phase 2: runway as evidence on the pace and phase-advance proposals, attached at their routes
    "apps/masterplan/routes/masterplan_router.py",
    # phase 3: asked for at the money check-in, its form and its reminder email (§6.1); neither measures the goal
    "apps/masterplan/routes/goals_router.py",
    "apps/masterplan/services/goal_check_ins.py",
    # decision 5: the planner's runway line, through the masterplan.planning_context job only the planner reads
    "apps/masterplan/services/planning_context.py",
}
_IMPORT = re.compile(r"apps\.masterplan(\.services)?\.capacity\b|\bCapacityDeclaration\b")


def test_nothing_that_scores_reads_capacity():
    root = Path(__file__).resolve().parents[2]
    readers = {
        p.relative_to(root).as_posix()
        for p in (root / "apps").rglob("*.py")
        if _IMPORT.search(p.read_text(encoding="utf-8"))
    }
    assert readers <= ALLOWED, f"capacity read outside the allowed modules: {sorted(readers - ALLOWED)}"


# ── routes ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def _as(app, uid):
    from AINDY.services.auth_service import get_current_user

    app.dependency_overrides[get_current_user] = lambda: {"sub": uid, "is_admin": False}


def _body(response):
    data = response.json()
    return data.get("data", data)


def test_the_record_route_answers_with_the_runway(app, client, mock_db, owner):
    _as(app, owner)
    response = client.post("/apps/capacity", json={"liquid_balance": 12000, "monthly_burn": 4000})
    assert response.status_code == 200, response.text[:300]
    body = _body(response)
    assert body["count"] == 1 and body["current"][0]["runway_months"] == 3.0
    assert client.post("/apps/capacity", json={"liquid_balance": 1, "monthly_burn": 1, "scope": "x"}).status_code == 422


def test_the_read_route_and_no_reading(app, client, mock_db, owner):
    _as(app, owner)
    response = client.get("/apps/capacity")
    assert response.status_code == 200, response.text[:300]
    assert _body(response)["current"] == []


def test_the_delete_route_is_the_owners_only(app, client, mock_db, owner):
    rid = cap.record(mock_db, owner, liquid_balance=100, monthly_burn=10, today=TODAY)["recent"][0]["id"]
    _as(app, str(uuid.uuid4()))
    assert client.delete(f"/apps/capacity/{rid}").status_code == 404
    rid = cap.record(mock_db, owner, liquid_balance=100, monthly_burn=10, today=TODAY)["recent"][0]["id"]
    _as(app, owner)
    response = client.delete(f"/apps/capacity/{rid}")
    assert response.status_code == 200, response.text[:300]
    assert all(r["id"] != rid for r in _body(response)["recent"])


# ── phase 2: runway beside the pace and phase-advance proposals (§4) ────────────────────────────────────────────────

def test_a_proposal_gets_months_and_dates_never_amounts(db_session, owner):
    cap.record(db_session, owner, liquid_balance=21000, monthly_burn=3000, as_of="2026-12-01", today=TODAY)
    ev = cap.for_proposal(db_session, owner, until=date(2028, 1, 1), today=TODAY)
    [r] = ev["readings"]
    assert r["runway_months"] == 7.0 and r["runs_out_on"] == "2027-07-02"
    assert r["short"] is True and ev["short"] is True and ev["stale"] is False
    assert "liquid_balance" not in r and "monthly_burn" not in r
    assert cap.for_proposal(db_session, owner, until=date(2027, 3, 1), today=TODAY)["short"] is False


def test_no_reading_gives_no_readings_and_no_shortfall(db_session, owner):
    ev = cap.for_proposal(db_session, owner, until=date(2028, 1, 1), today=TODAY)
    assert ev["readings"] == [] and ev["short"] is False


def test_the_pace_route_helper_measures_the_retarget_date(db_session, owner):
    from apps.masterplan.routes.masterplan_router import _with_runway_for_pace

    cap.record(db_session, owner, liquid_balance=9000, monthly_burn=3000)
    result = {"proposed": True, "evidence": {"projected_completion_date": "2099-01-01T00:00:00+00:00",
                                             "target_date": "2030-12-31T00:00:00+00:00"}}
    out = _with_runway_for_pace(db_session, owner, result)
    assert out["runway"]["until"] == "2099-01-01" and out["runway"]["short"] is True
    assert out["proposed"] is True  # evidence only: the proposal itself is unchanged


def test_the_phase_route_helper_measures_the_phase_it_would_open(db_session, owner):
    from apps.masterplan.routes.masterplan_router import _with_runway_for_phase

    cap.record(db_session, owner, liquid_balance=21000, monthly_burn=3000)
    proposed = {"proposed": True, "phase": {"name": "Foundation"}, "evidence": {"window_end": None},
                "next_phase": {"name": "Platform", "duration_months": 12}}
    out = _with_runway_for_phase(db_session, owner, proposed)
    assert out["runway"]["needs_months"] == 12 and out["runway"]["short"] is True
    quiet = {"proposed": False, "phase": {"name": "Foundation"}, "evidence": {"window_end": "2027-03-01T00:00:00"},
             "next_phase": {"name": "Platform", "duration_months": 12}}
    out = _with_runway_for_phase(db_session, owner, quiet)
    assert out["runway"]["until"] == "2027-03-01" and out["runway"]["needs_months"] is None
    assert _with_runway_for_phase(db_session, owner, {"proposed": False, "reason": "no_phases"}) == {
        "proposed": False, "reason": "no_phases"}


# ── phase 3: asked for at the money check-in (§6.1) ─────────────────────────────────────────────────────────────────

def test_a_check_in_carries_both_numbers_or_neither():
    assert cap.check_reading(None, None) is False
    assert cap.check_reading(12000, 3000) is True
    for args in ((12000, None), (None, 3000), (-1, 3000)):
        with pytest.raises(ValueError):
            cap.check_reading(*args)


def test_only_a_currency_unit_is_a_money_goal():
    assert cap.is_currency("USD") and not cap.is_currency("posts") and not cap.is_currency(None)


def test_the_prompt_asks_when_there_is_no_reading_or_it_is_older_than_the_period(db_session, owner):
    assert "no runway reading yet" in cap.check_in_prompt(db_session, owner, "monthly", TODAY)
    cap.record(db_session, owner, liquid_balance=1, monthly_burn=1, as_of="2026-12-10", today=TODAY)
    assert cap.check_in_prompt(db_session, owner, "monthly", TODAY) is None
    assert "13 days ago" in cap.check_in_prompt(db_session, owner, "weekly", TODAY)


def _money_goal(db, owner, unit="USD"):
    from apps.masterplan.services import goal_seeding as seeding
    from apps.masterplan.services import goal_service as gs

    goal = gs.create_goal(db, user_id=owner, name="Financial Freedom", source="anchor", measure="anchor",
                          target_value=1_000_000, unit=unit, priority=0.9)
    seeding.update_goal(db, owner, goal["id"], {"check_in_cadence": "monthly"})
    return goal["id"]


def test_the_money_reminder_asks_for_runway_and_another_does_not(db_session, owner, monkeypatch):
    from apps.masterplan.services import goal_check_ins as ci

    _money_goal(db_session, owner)
    other = str(uuid.uuid4())
    _money_goal(db_session, other, unit="posts")
    monkeypatch.setattr(ci, "_recipient", lambda db, user_id: "someone@example.test")
    sent = []
    ci.remind_due(db_session, send=lambda **kw: sent.append(kw) or {"success": True})
    mine = [m for m in sent if m["user_id"] == owner]
    theirs = [m for m in sent if m["user_id"] == other]
    assert len(mine) == 1 and "no runway reading yet" in mine[0]["body"] and "optional" in mine[0]["body"]
    assert len(theirs) == 1 and "runway" not in theirs[0]["body"]


def test_the_check_in_route_records_the_runway_with_it(app, client, mock_db, owner):
    gid = _money_goal(mock_db, owner)
    _as(app, owner)
    response = client.post(f"/apps/goals/{gid}/check-ins",
                           json={"amount": 500, "liquid_balance": 21000, "monthly_burn": 3000})
    assert response.status_code == 200, response.text[:300]
    body = _body(response)
    assert body["runway_recorded"] is True and body["check_in"]["count"] == 1


def test_half_a_runway_reading_refuses_the_check_in_before_anything_is_written(app, client, mock_db, owner):
    gid = _money_goal(mock_db, owner)
    _as(app, owner)
    response = client.post(f"/apps/goals/{gid}/check-ins", json={"amount": 500, "liquid_balance": 21000})
    assert response.status_code == 422
    from apps.masterplan.services import goal_check_ins as ci
    from apps.masterplan.services import goal_seeding as seeding

    assert ci.total(mock_db, seeding._owned(mock_db, owner, gid)) == (0.0, 0)


# ── decision 5: the planner's runway line ───────────────────────────────────────────────────────────────────────────

def test_the_planner_gets_months_and_age_never_amounts(db_session, owner):
    assert cap.for_planner(db_session, owner, TODAY) == []
    cap.record(db_session, owner, liquid_balance=21000, monthly_burn=3000, as_of="2026-12-01", today=TODAY)
    [r] = cap.for_planner(db_session, owner, TODAY)
    assert r == {"scope": "combined", "runway_months": 7.0, "as_of": "2026-12-01", "staleness_days": 22, "stale": False}


def test_the_planning_context_carries_runway(db_session, owner):
    from apps.masterplan.services import goal_service as gs
    from apps.masterplan.services.planning_context import build_planning_context

    gs.create_goal(db_session, user_id=owner, name="Read more", measure="declared")
    cap.record(db_session, owner, liquid_balance=9000, monthly_burn=3000)
    context = build_planning_context(user_id=uuid.UUID(owner), db=db_session)
    assert [r["runway_months"] for r in context["runway"]] == [3.0]


def test_the_runway_line_in_the_plan_block():
    from apps.agent.agents.runtime_extensions import _render_plan_block, _runway_line

    assert _runway_line([]) == ""
    line = _runway_line([
        {"scope": "combined", "runway_months": 7.0, "as_of": "2026-12-01", "staleness_days": 22, "stale": False},
        {"scope": "business", "runway_months": 3.0, "as_of": "2026-10-01", "staleness_days": 83, "stale": True},
    ])
    assert line.startswith("Runway (how long the user's money lasts with no new income; feasibility, never progress)")
    assert "7.0 months, as of 2026-12-01" in line and "3.0 months (business), 83 days old" in line
    block = _render_plan_block({"masterplan_id": None, "goals": [{"name": "Read more", "measure": "declared"}],
                                "runway": [{"scope": "combined", "runway_months": 7.0, "as_of": "2026-12-01",
                                            "staleness_days": 0, "stale": False}]})
    assert "Runway (" in block
    assert "Runway" not in _render_plan_block({"masterplan_id": None, "goals": [{"name": "x", "measure": "declared"}]})
