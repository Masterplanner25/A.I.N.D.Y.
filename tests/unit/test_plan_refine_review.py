"""MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2, step (b) (owner, 2026-12-20): the review.

Several changes staged together and confirmed with one reason; a reason is required here (decision 3). Every change is
checked against the plan before any applies, so a review naming something not on the plan changes nothing. Then the
changes apply in order and one refinement records them all.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from apps.masterplan.masterplan import MasterPlan
from apps.masterplan.services import plan_refinements as refinements
from apps.masterplan.services import strategy_layer_service as layer
from apps.masterplan.services.plan_refine import RefineRefused, refine
from apps.masterplan.strategy_layer import PlanStrategy
from apps.tasks.models import Task

pytestmark = pytest.mark.app_profile

USER = uuid.uuid4()


@pytest.fixture
def plan(db_session):
    row = MasterPlan(start_date=datetime(2026, 1, 1), duration_years=5.0, target_date=datetime(2031, 1, 1),
                     user_id=USER, status="locked", structure_json={})
    db_session.add(row)
    db_session.commit()
    db_session.refresh(row)
    return row


@pytest.fixture
def parts(db_session, plan):
    o1 = layer.create_objective(db_session, user_id=USER, masterplan_id=plan.id, name="Platform Enablement")
    o2 = layer.create_objective(db_session, user_id=USER, masterplan_id=plan.id, name="Partnership Development")
    p1 = layer.create_phase(db_session, user_id=USER, masterplan_id=plan.id, name="Foundation Building", ordinal=1)
    p2 = layer.create_phase(db_session, user_id=USER, masterplan_id=plan.id, name="Expansion", ordinal=2)
    ip = layer.create_strategy(db_session, user_id=USER, masterplan_id=plan.id, name="Build Intellectual Property",
                               objective_id=o1["id"], phase_id=p1["id"], origin="emergent")
    pub = layer.create_strategy(db_session, user_id=USER, masterplan_id=plan.id, name="Publish",
                                objective_id=o2["id"], phase_id=p1["id"])
    return {"o1": o1["id"], "o2": o2["id"], "p1": p1["id"], "p2": p2["id"], "ip": ip["id"], "pub": pub["id"]}


def _task(db, plan, name, *, strategy_id=None, status="pending"):
    row = Task(name=name, user_id=USER, status=status, priority="medium", masterplan_id=plan.id,
               strategy_id=strategy_id, duration=1.0)
    db.add(row)
    db.commit()
    return row


def _strategy(db, sid):
    db.expire_all()
    return db.query(PlanStrategy).filter(PlanStrategy.id == sid).one()


def test_one_review_applies_every_change_and_records_them_under_one_reason(db_session, plan, parts):
    loose = _task(db_session, plan, "Outline the books")
    result = refine(db_session, plan, USER, reason="The books are how the IP gets built", changes=[
        {"op": "add_task", "strategy_id": parts["ip"], "name": "Write The Masterplan Project", "estimated_hours": 40},
        {"op": "attach_tasks", "strategy_id": parts["ip"], "task_ids": [loose.id]},
        {"op": "displace", "strategy_id": parts["pub"], "note": "Partnerships instead"},
        {"op": "add_strategy", "name": "Partner pilots", "objective_id": parts["o2"], "phase_id": parts["p2"]},
        {"op": "rename_strategy", "strategy_id": parts["ip"], "description": "Books, Nodus, the runtime"},
    ])
    assert result["failed"] is None and result["applied"] == 5
    [ref] = refinements.list_refinements(db_session, masterplan_id=plan.id)
    assert ref["reason"] == "The books are how the IP gets built" and ref["trigger"] == "owner"
    assert [c["kind"] for c in ref["changes"]] == [
        "task_added", "tasks_attached", "strategy_displaced", "strategy_added", "strategy_renamed"]
    db_session.expire_all()
    book = db_session.query(Task).filter(Task.name == "Write The Masterplan Project").one()
    assert book.strategy_id == parts["ip"] and book.masterplan_id == plan.id and book.phase_id == parts["p1"]
    assert book.duration == 40
    assert db_session.query(Task).get(loose.id).strategy_id == parts["ip"]
    assert _strategy(db_session, parts["pub"]).status == "displaced"
    assert _strategy(db_session, parts["ip"]).description == "Books, Nodus, the runtime"
    assert ref["changes"][3]["to"]["objective"]["name"] == "Partnership Development"


def test_a_review_needs_a_reason(db_session, plan, parts):
    with pytest.raises(RefineRefused, match="reason"):
        refine(db_session, plan, USER, reason="   ", changes=[{"op": "start", "strategy_id": parts["pub"]}])


@pytest.mark.parametrize("bad", [
    {"op": "start", "strategy_id": "not-on-this-plan"},
    {"op": "set_objective", "strategy_id": "PUB", "objective_id": "elsewhere"},
    {"op": "move", "strategy_id": "PUB", "phase_id": "elsewhere"},
    {"op": "conclude", "strategy_id": "PUB"},
    {"op": "add_task", "strategy_id": "PUB", "name": "  "},
    {"op": "remove_task", "task_id": 999999},
    {"op": "delete_the_plan"},
])
def test_anything_not_on_the_plan_refuses_the_whole_review_before_anything_moves(db_session, plan, parts, bad):
    bad = {k: (parts["pub"] if v == "PUB" else v) for k, v in bad.items()}
    with pytest.raises(RefineRefused):
        refine(db_session, plan, USER, reason="why", changes=[{"op": "start", "strategy_id": parts["pub"]}, bad])
    assert _strategy(db_session, parts["pub"]).status == "proposed"
    assert refinements.list_refinements(db_session, masterplan_id=plan.id) == []


def test_a_completed_task_stays_and_a_finished_strategy_takes_no_new_tasks(db_session, plan, parts):
    done = _task(db_session, plan, "Write a chapter", strategy_id=parts["ip"], status="completed")
    with pytest.raises(RefineRefused, match="record of work done"):
        refine(db_session, plan, USER, reason="tidy", changes=[{"op": "remove_task", "task_id": done.id}])
    refine(db_session, plan, USER, reason="set aside", changes=[{"op": "displace", "strategy_id": parts["pub"]}])
    with pytest.raises(RefineRefused, match="finished"):
        refine(db_session, plan, USER, reason="more", changes=[
            {"op": "add_task", "strategy_id": parts["pub"], "name": "Another post"}])


def test_removing_an_open_task_deletes_it_and_says_where_it_was(db_session, plan, parts):
    stale = _task(db_session, plan, "Old idea", strategy_id=parts["ip"])
    refine(db_session, plan, USER, reason="not doing it", changes=[{"op": "remove_task", "task_id": stale.id}])
    db_session.expire_all()
    assert db_session.query(Task).get(stale.id) is None
    [ref] = refinements.list_refinements(db_session, masterplan_id=plan.id)
    assert ref["changes"][0]["kind"] == "task_removed" and ref["changes"][0]["label"] == "Old idea"
    assert ref["changes"][0]["from"]["strategy"]["name"] == "Build Intellectual Property"


def test_moves_that_change_nothing_are_not_recorded(db_session, plan, parts):
    result = refine(db_session, plan, USER, reason="checking", changes=[
        {"op": "set_objective", "strategy_id": parts["ip"], "objective_id": parts["o1"]},
        {"op": "move", "strategy_id": parts["ip"], "phase_id": parts["p1"]},
    ])
    assert result == {"refinement": None, "applied": 0, "failed": None}
    assert refinements.list_refinements(db_session, masterplan_id=plan.id) == []


def test_a_failure_while_applying_keeps_what_applied_and_says_where_it_stopped(db_session, plan, parts, monkeypatch):
    from apps.masterplan.services import plan_refine

    def broken(*a, **k):
        raise ValueError("the database went away")

    monkeypatch.setattr(plan_refine.layer, "displace_strategy", broken)
    # On SQLite the test session's rollback reaches back past rows the services committed; on PostgreSQL it does not.
    monkeypatch.setattr(db_session, "rollback", lambda: None)
    result = refine(db_session, plan, USER, reason="partway", changes=[
        {"op": "start", "strategy_id": parts["pub"]},
        {"op": "displace", "strategy_id": parts["pub"]},
        {"op": "move", "strategy_id": parts["ip"], "phase_id": parts["p2"]},
    ])
    assert result["applied"] == 1
    assert result["failed"] == {"index": 1, "op": "displace", "message": "the database went away"}
    assert _strategy(db_session, parts["pub"]).status == "active"
    assert _strategy(db_session, parts["ip"]).phase_id == parts["p1"], "nothing after the failure applies"
    [ref] = refinements.list_refinements(db_session, masterplan_id=plan.id)
    assert ref["evidence"]["stopped_at"]["op"] == "displace"


def test_a_proposal_can_open_the_review_but_the_agent_cannot_confirm_one(db_session, plan, parts):
    refine(db_session, plan, USER, reason="phase done early", trigger="phase_advance",
           evidence={"early_by_days": 40}, changes=[{"op": "move", "strategy_id": parts["pub"], "phase_id": parts["p2"]}])
    [ref] = refinements.list_refinements(db_session, masterplan_id=plan.id)
    assert ref["trigger"] == "phase_advance" and ref["evidence"] == {"early_by_days": 40}
    with pytest.raises(RefineRefused, match="trigger"):
        refine(db_session, plan, USER, reason="x", trigger="agent",
               changes=[{"op": "start", "strategy_id": parts["pub"]}])
