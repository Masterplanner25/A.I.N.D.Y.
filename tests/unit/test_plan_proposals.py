"""MASTERPLAN_REFINE_VS_REVISE_SPEC §7.11, step (d) (owner, 2026-12-21): the agent proposes, the owner answers.

The agent proposes a new strategy or a strategy concluded, each with why. Nothing changes until the owner accepts it,
which is the review with the change staged; confirming records one refinement with `trigger = "agent"`. A dismissed
proposal is not made again (unless a conclude's tasks changed), an open one goes stale when its subject changes, at
most three wait at once, and the rule's conclude card carries the agent's conclude on the same strategy. The phase and
pace proposals open the same review (decision 6), through two new changes: `close_phase` and `retarget`.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from apps.masterplan.masterplan import MasterPlan
from apps.masterplan.plan_refinements import PlanProposal, PlanRefinement
from apps.masterplan.services import plan_proposals as proposals
from apps.masterplan.services import strategy_layer_service as layer
from apps.masterplan.services.plan_refine import RefineRefused, refine
from apps.masterplan.strategy_layer import PlanPhase, PlanStrategy
from apps.tasks.models import Task

pytestmark = pytest.mark.app_profile

USER = uuid.uuid4()


@pytest.fixture
def plan(db_session):
    row = MasterPlan(start_date=datetime(2026, 1, 1), duration_years=5.0, target_date=datetime(2031, 1, 1),
                     user_id=USER, status="active", is_active=True, version_label="V1")
    db_session.add(row)
    db_session.commit()
    db_session.refresh(row)
    o1 = layer.create_objective(db_session, user_id=USER, masterplan_id=row.id, name="Platform Enablement")
    p1 = layer.create_phase(db_session, user_id=USER, masterplan_id=row.id, name="Foundation Building", ordinal=1)
    p2 = layer.create_phase(db_session, user_id=USER, masterplan_id=row.id, name="Scale", ordinal=2)
    ip = layer.create_strategy(db_session, user_id=USER, masterplan_id=row.id, name="Build Intellectual Property",
                               objective_id=o1["id"], phase_id=p1["id"])
    layer.start_strategy(db_session, strategy_id=ip["id"])
    old = layer.create_strategy(db_session, user_id=USER, masterplan_id=row.id, name="Cold outreach",
                                objective_id=o1["id"])
    layer.start_strategy(db_session, strategy_id=old["id"])
    layer.conclude_strategy(db_session, strategy_id=old["id"], outcome="did_not_work")
    task = Task(name="Write the book", user_id=USER, status="pending", masterplan_id=row.id, strategy_id=ip["id"],
                phase_id=p1["id"], priority="medium")
    db_session.add(task)
    db_session.commit()
    return {"plan": row, "o1": o1["id"], "p1": p1["id"], "p2": p2["id"], "ip": ip["id"], "task": task.id}


def _new(name="Partner with creator platforms", **extra):
    return {"kind": "new_strategy", "name": name, "objective": "Platform Enablement", "phase": "Foundation Building",
            "why": "The goal has no strategy reaching partners.", **extra}


def _conclude(sid, **extra):
    return {"kind": "conclude_strategy", "strategy_id": sid, "outcome": "inconclusive",
            "why": "No task has moved in six weeks.", **extra}


def test_a_proposal_is_stored_and_changes_nothing(db_session, plan):
    out = proposals.propose(db_session, USER, _new(tasks=["Draft the pitch", "List ten platforms"]))
    assert out["proposed"] is True and out["proposal_id"]
    row = db_session.get(PlanProposal, out["proposal_id"])
    assert row.status == "open" and row.kind == "new_strategy"
    # Named by objective and phase name, stored by id: the review applies it unchanged.
    assert row.change == {"op": "add_strategy", "name": "Partner with creator platforms", "objective_id": plan["o1"],
                          "phase_id": plan["p1"], "origin": "planned",
                          "tasks": [{"name": "Draft the pitch"}, {"name": "List ten platforms"}]}
    assert db_session.query(PlanStrategy).filter(PlanStrategy.name == "Partner with creator platforms").count() == 0


@pytest.mark.parametrize("args, says", [
    ({"kind": "new_strategy", "name": "X"}, "say why"),
    ({"kind": "rename", "why": "w"}, "kind is"),
    (_new(name="build intellectual property"), "already on the plan"),
    (_new(name="Cold outreach"), "was tried and ended (did_not_work)"),
    (_new(objective="Nope"), "no objective"),
    ({"kind": "conclude_strategy", "strategy_id": "missing", "outcome": "worked", "why": "w"}, "no such strategy"),
])
def test_what_the_agent_cannot_propose_is_refused_with_a_reason(db_session, plan, args, says):
    out = proposals.propose(db_session, USER, args)
    assert out["proposed"] is False and says in out["reason"]
    assert db_session.query(PlanProposal).count() == 0


def test_a_conclude_needs_an_active_strategy_and_an_outcome(db_session, plan):
    old = db_session.query(PlanStrategy).filter(PlanStrategy.name == "Cold outreach").one()
    assert "only an active strategy" in proposals.propose(db_session, USER, _conclude(old.id))["reason"]
    assert "outcome is one of" in proposals.propose(db_session, USER, _conclude(plan["ip"], outcome="meh"))["reason"]
    assert proposals.propose(db_session, USER, _conclude(plan["ip"]))["proposed"] is True


def test_the_same_proposal_is_not_made_twice_and_three_wait_at_most(db_session, plan):
    first = proposals.propose(db_session, USER, _new())
    again = proposals.propose(db_session, USER, _new())
    assert again["proposed"] is False and again["proposal_id"] == first["proposal_id"]
    assert proposals.propose(db_session, USER, _new(name="Second"))["proposed"] is True
    assert proposals.propose(db_session, USER, _new(name="Third"))["proposed"] is True
    fourth = proposals.propose(db_session, USER, _new(name="Fourth"))
    assert fourth["proposed"] is False and "3 proposals are already waiting" in fourth["reason"]


def test_a_dismissed_proposal_stays_dismissed_unless_its_tasks_change(db_session, plan):
    made = proposals.propose(db_session, USER, _new())
    proposals.dismiss(db_session, plan["plan"], made["proposal_id"], note="not this year")
    again = proposals.propose(db_session, USER, _new())
    assert again["proposed"] is False and "not this year" in again["reason"]

    concl = proposals.propose(db_session, USER, _conclude(plan["ip"]))
    proposals.dismiss(db_session, plan["plan"], concl["proposal_id"])
    assert proposals.propose(db_session, USER, _conclude(plan["ip"]))["proposed"] is False
    db_session.add(Task(name="Chapter two", user_id=USER, status="pending", masterplan_id=plan["plan"].id,
                        strategy_id=plan["ip"], phase_id=plan["p1"], priority="medium"))
    db_session.commit()
    assert proposals.propose(db_session, USER, _conclude(plan["ip"]))["proposed"] is True


def test_accepting_is_the_review_and_records_an_agent_refinement(db_session, plan):
    made = proposals.propose(db_session, USER, _new(tasks=["Draft the pitch"]))
    row = db_session.get(PlanProposal, made["proposal_id"])
    with pytest.raises(RefineRefused):  # the agent trigger means a proposal is being accepted
        refine(db_session, plan["plan"], USER, reason="r", changes=[dict(row.change)], trigger="agent")

    out = refine(db_session, plan["plan"], USER, reason="Partners are the gap.", changes=[dict(row.change)],
                 proposal_ids=[row.id])
    assert out["applied"] == 2 and out["failed"] is None
    created = db_session.query(PlanStrategy).filter(PlanStrategy.name == "Partner with creator platforms").one()
    assert created.objective_id == plan["o1"] and created.phase_id == plan["p1"]
    assert db_session.query(Task).filter(Task.strategy_id == created.id, Task.name == "Draft the pitch").count() == 1
    rec = db_session.query(PlanRefinement).one()
    assert rec.trigger == "agent" and rec.reason == "Partners are the gap."
    assert rec.evidence["proposals"] == [{"id": row.id, "kind": "new_strategy",
                                          "why": "The goal has no strategy reaching partners."}]
    db_session.expire_all()
    row = db_session.get(PlanProposal, made["proposal_id"])
    assert row.status == "accepted" and row.refinement_id == rec.id
    # Accepted once: a second review cannot accept it again.
    with pytest.raises(RefineRefused, match="already accepted"):
        refine(db_session, plan["plan"], USER, reason="r", changes=[{"op": "start", "strategy_id": created.id}],
               proposal_ids=[row.id])


def test_an_open_proposal_goes_stale_when_its_subject_changes(db_session, plan):
    concl = proposals.propose(db_session, USER, _conclude(plan["ip"]))["proposal_id"]
    new = proposals.propose(db_session, USER, _new())["proposal_id"]
    layer.conclude_strategy(db_session, strategy_id=plan["ip"], outcome="worked")
    layer.create_strategy(db_session, user_id=USER, masterplan_id=plan["plan"].id, name="Partner with creator platforms")
    assert proposals.for_plan(db_session, plan["plan"])["proposals"] == []
    assert {db_session.get(PlanProposal, i).status for i in (concl, new)} == {"stale"}


def test_a_revised_plan_leaves_its_proposals_stale(db_session, plan):
    made = proposals.propose(db_session, USER, _new())["proposal_id"]
    plan["plan"].is_active = False
    db_session.commit()
    assert proposals.waiting(db_session, USER) == {"masterplan_id": None, "waiting": 0}
    proposals.for_plan(db_session, plan["plan"])
    assert db_session.get(PlanProposal, made).status == "stale"


def test_the_agents_conclude_shares_the_rules_card(db_session, plan):
    task = db_session.get(Task, plan["task"])
    task.status = "completed"
    db_session.commit()
    made = proposals.propose(db_session, USER, _conclude(plan["ip"], outcome="worked"))["proposal_id"]
    listed = proposals.for_plan(db_session, plan["plan"])["proposals"]
    assert [p["on_rule_card"] for p in listed] == [True]
    assert proposals.agent_concludes(db_session, plan["plan"]) == {
        plan["ip"]: {"id": made, "why": "No task has moved in six weeks.", "outcome": "worked"}}
    proposals.dismiss_with_rule(db_session, plan["plan"], plan["ip"])
    assert db_session.get(PlanProposal, made).status == "dismissed"


def test_the_agent_is_shown_what_it_proposed(db_session, plan):
    from apps.agent.agents.runtime_extensions import _render_plan_block
    from apps.masterplan.services.planning_context import build_planning_context

    proposals.propose(db_session, USER, _new())
    gone = proposals.propose(db_session, USER, _conclude(plan["ip"]))["proposal_id"]
    proposals.dismiss(db_session, plan["plan"], gone, note="still early")
    block = _render_plan_block(build_planning_context(user_id=USER, db=db_session))
    assert "Your proposals waiting for the user" in block and "new strategy 'Partner with creator platforms'" in block
    assert f"conclude strategy_id {plan['ip']} (inconclusive); the user said: still early" in block


def test_a_phase_close_and_a_retarget_are_changes_in_the_review(db_session, plan, monkeypatch):
    # The phase's one strategy finishes, so the phase-advance proposal stands; the review closes the phase.
    layer.conclude_strategy(db_session, strategy_id=plan["ip"], outcome="worked")
    out = refine(db_session, plan["plan"], USER, reason="Foundation is done.", trigger="phase_advance",
                 changes=[{"op": "close_phase", "phase_id": plan["p1"]}])
    assert out["failed"] is None and out["applied"] == 2
    db_session.expire_all()
    assert db_session.get(PlanPhase, plan["p1"]).status == "complete"
    assert db_session.get(PlanPhase, plan["p2"]).status == "active"
    rec = db_session.query(PlanRefinement).one()
    assert rec.trigger == "phase_advance" and [c["kind"] for c in rec.changes] == ["phase_closed", "phase_opened"]
    assert "phase_advance" in rec.evidence  # what the close handed the review

    import apps.masterplan.services.pace as pace

    monkeypatch.setattr(pace, "confirm_pace_review", lambda db, **kw: {
        "target_date_from": "2031-01-01", "target_date_to": "2030-06-01"})
    out = refine(db_session, plan["plan"], USER, reason="Ahead of pace.", trigger="pace",
                 changes=[{"op": "retarget"}])
    assert out["applied"] == 1
    last = db_session.query(PlanRefinement).order_by(PlanRefinement.created_at.desc()).first()
    assert last.changes[0]["kind"] == "target_date_moved" and last.changes[0]["to"] == "2030-06-01"


def test_the_routes_list_and_dismiss(client, app, db_session, plan):
    from AINDY.services.auth_service import get_current_user

    made = proposals.propose(db_session, USER, _new())["proposal_id"]
    listed = proposals.for_plan(db_session, plan["plan"])["proposals"]
    assert [p["id"] for p in listed] == [made] and listed[0]["on_rule_card"] is False
    assert proposals.waiting(db_session, USER)["waiting"] == 1
    plan_id = plan["plan"].id
    # HTTP last: a pipeline request on the unit DB empties the test's rows (tests/CLAUDE.md pattern in this suite).
    app.dependency_overrides[get_current_user] = lambda: {"sub": str(USER), "is_admin": False}
    res = client.post(f"/apps/masterplans/{plan_id}/proposals/{made}/dismiss", json={"note": "no"})
    assert res.status_code == 200, res.text
    assert res.json()["status"] == "dismissed" and res.json()["note"] == "no"
