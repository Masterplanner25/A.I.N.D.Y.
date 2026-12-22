"""MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2 (owner, 2026-12-20): every move that changes the plan in place is recorded.

A refinement is an event, not a mutation (§4): what changed, from what to what, why (the person's reason, optional on
a single move: decision 3) and what prompted it. A move that changes nothing records nothing. The record is
append-only and read newest first.
"""
from __future__ import annotations

import ast
import inspect
import time
import uuid
from datetime import datetime

import pytest

from apps.masterplan.masterplan import MasterPlan
from apps.masterplan.plan_refinements import PlanRefinement
from apps.masterplan.services import plan_refinements as refinements
from apps.masterplan.services import strategy_layer_service as layer

pytestmark = pytest.mark.app_profile


def _as_user(app, user_id):
    from AINDY.services.auth_service import get_current_user

    app.dependency_overrides[get_current_user] = lambda: {"sub": str(user_id), "is_admin": False}


@pytest.fixture
def owner():
    return uuid.uuid4()


@pytest.fixture
def plan(db_session, owner):
    row = MasterPlan(start_date=datetime(2026, 1, 1), duration_years=5.0, target_date=datetime(2031, 1, 1),
                     user_id=owner, status="locked", structure_json={})
    db_session.add(row)
    db_session.commit()
    db_session.refresh(row)
    return row


@pytest.fixture
def parts(db_session, plan, owner):
    o1 = layer.create_objective(db_session, user_id=owner, masterplan_id=plan.id, name="Platform Enablement")
    o2 = layer.create_objective(db_session, user_id=owner, masterplan_id=plan.id, name="Partnership Development")
    p1 = layer.create_phase(db_session, user_id=owner, masterplan_id=plan.id, name="Foundation Building", ordinal=1)
    p2 = layer.create_phase(db_session, user_id=owner, masterplan_id=plan.id, name="Expansion", ordinal=2)
    return {"o1": o1["id"], "o2": o2["id"], "p1": p1["id"], "p2": p2["id"]}


def _router():
    from apps.masterplan.routes import masterplan_router

    return masterplan_router


def _history(db, plan):
    return refinements.list_refinements(db, masterplan_id=plan.id)


# The routes are tested through the helpers they call. A POST through the test client on the SQLite unit database
# rolls the test's own rows back (true before this change too), so the HTTP path is the read below and the live check.


def test_a_move_records_its_change_and_reason(db_session, plan, parts, owner):
    r = _router()
    r._refined(db_session, plan.id, str(owner), [refinements.change(
        "strategy_added", "s1", "Write the three books", None,
        {"objective": r._named(db_session, "PlanObjective", parts["o1"]),
         "phase": r._named(db_session, "PlanPhase", parts["p1"])},
    )], reason="The books are intellectual property")
    [ref] = _history(db_session, plan)
    assert ref["kind"] == "refine" and ref["trigger"] == "owner"
    assert ref["reason"] == "The books are intellectual property"
    [c] = ref["changes"]
    assert c["kind"] == "strategy_added" and c["label"] == "Write the three books"
    assert c["to"]["objective"] == {"id": parts["o1"], "name": "Platform Enablement"}
    assert c["to"]["phase"]["name"] == "Foundation Building"


def test_a_lifecycle_step_records_only_when_the_status_moved(db_session, plan, owner):
    r = _router()
    r._status_changed(db_session, plan.id, str(owner), "strategy_started",
                      {"id": "s1", "name": "Publish", "status": "active"}, "active", None)
    assert _history(db_session, plan) == []
    r._status_changed(db_session, plan.id, str(owner), "strategy_displaced",
                      {"id": "s1", "name": "Publish", "status": "displaced"}, "active", "Did partnerships instead")
    [ref] = _history(db_session, plan)
    assert ref["changes"][0]["from"] == "active" and ref["changes"][0]["to"] == "displaced"
    assert ref["reason"] == "Did partnerships instead"


def test_a_name_survives_a_missing_row(db_session, plan, parts):
    r = _router()
    assert r._named(db_session, "PlanPhase", parts["p2"]) == {"id": parts["p2"], "name": "Expansion"}
    assert r._named(db_session, "PlanObjective", "gone") == {"id": "gone", "name": None}
    assert r._named(db_session, "PlanObjective", None) is None


def test_the_history_is_newest_first_and_read_over_http(client, app, db_session, plan, owner):
    for label in ("first", "second"):
        time.sleep(0.05)   # Windows' clock ticks about every 15 ms
        refinements.record(db_session, masterplan_id=plan.id, user_id=owner,
                           changes=[refinements.change("strategy_added", label, label)])
    _as_user(app, owner)
    r = client.get(f"/apps/masterplans/{plan.id}/refinements")
    assert r.status_code == 200, r.text
    assert [h["changes"][0]["label"] for h in r.json()["refinements"]] == ["second", "first"]


def test_another_users_plan_history_is_not_found(client, app, plan, owner):
    _as_user(app, uuid.uuid4())
    r = client.get(f"/apps/masterplans/{plan.id}/refinements")
    assert r.status_code == 404


def test_a_record_that_fails_to_write_does_not_raise(db_session, plan, owner, monkeypatch):
    def broken(*a, **k):
        raise RuntimeError("database gone")

    monkeypatch.setattr(db_session, "commit", broken)
    got = refinements.record(db_session, masterplan_id=plan.id, user_id=owner,
                             changes=[refinements.change("strategy_added", "s1", "X")])
    assert got is None


def test_reasons_are_trimmed_and_an_unknown_trigger_is_refused(db_session, plan, owner):
    got = refinements.record(db_session, masterplan_id=plan.id, user_id=owner, reason="   ",
                             changes=[refinements.change("strategy_added", "s1", "X")])
    assert got["reason"] is None
    with pytest.raises(ValueError):
        refinements.record(db_session, masterplan_id=plan.id, user_id=owner, trigger="whim",
                           changes=[refinements.change("strategy_added", "s1", "X")])
    assert refinements.record(db_session, masterplan_id=plan.id, user_id=owner, changes=[]) is None
    assert db_session.query(PlanRefinement).count() == 1


# Every route that changes a plan in place records. A new one that does not is caught here, not in the history.
CHANGING_ROUTES = {
    "confirm_phase_advance_route", "confirm_pace_route", "reopen_phase_route", "create_strategy_route",
    "promote_task_route", "start_strategy_route", "conclude_strategy_route", "abandon_strategy_route",
    "displace_strategy_route", "set_strategy_objective_route", "move_strategy_route", "attach_tasks_route",
    "refine_plan_route",
}
# Routes that write but do not refine a plan: a dismissal declines a proposal; lock and activate make or switch plans;
# revise opens a Genesis session, and the revise itself is recorded when that session locks (plan_revise.carry_forward).
NOT_CHANGES = {"dismiss_phase_advance_route", "dismiss_pace_route", "dismiss_strategy_conclusion_route",
               "lock_plan", "activate_masterplan", "activate_masterplan_cascade", "revise_plan_route",
               "dismiss_plan_proposal_route"}


def test_every_plan_changing_route_records_a_refinement():
    from apps.masterplan.routes import masterplan_router

    tree = ast.parse(inspect.getsource(masterplan_router))
    posts = {}
    for node in tree.body:
        if isinstance(node, ast.AsyncFunctionDef):
            for dec in node.decorator_list:
                if (isinstance(dec, ast.Call) and getattr(dec.func, "attr", "") == "post"
                        and dec.args and "/{plan_id}/" in getattr(dec.args[0], "value", "")):
                    posts[node.name] = {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}
    assert set(posts) == CHANGING_ROUTES | NOT_CHANGES, "a new plan route: does it change the plan? classify it here"
    for name in CHANGING_ROUTES:
        assert posts[name] & {"_refined", "_status_changed", "refine"}, f"{name} changes the plan and records nothing"
