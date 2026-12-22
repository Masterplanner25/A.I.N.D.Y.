"""MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3, step (c) (owner, 2026-12-20): revise, a new version that keeps what holds.

"Revise this plan" opens a Genesis session seeded from the plan. Locking it makes the next version and carries forward
what it keeps: an objective kept by name (or by the owner's choice) names the one it came from, its goal and work links
follow it, live strategies move with their open tasks. Finished strategies, completed tasks and retired objectives
stay on the old version. A live strategy under a dropped objective refuses the lock until the owner re-homes it or sets
it aside (decision 4).
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from apps.masterplan.goals import Goal, GoalObjective
from apps.masterplan.masterplan import GenesisSessionDB, MasterPlan
from apps.masterplan.services import plan_refinements as refinements
from apps.masterplan.services import strategy_layer_service as layer
from apps.masterplan.services.masterplan_factory import create_masterplan_from_genesis
from apps.masterplan.services.plan_revise import ReviseRefused, preview, resolve, start_revise
from apps.masterplan.strategy_layer import PlanObjective, PlanStrategy
from apps.masterplan.work_model import Work, WorkObjective
from apps.tasks.models import Task

pytestmark = pytest.mark.app_profile

USER = uuid.uuid4()
WORTH = [
    {"label": "Nodus", "kind": "strategic", "value": "critical", "quote": "Nodus is critical", "verified": True},
    {"label": "Guess", "kind": "strategic", "value": "low", "quote": "never said", "verified": False},
]


@pytest.fixture
def old(db_session):
    origin = GenesisSessionDB(user_id=USER, status="locked", synthesis_ready=True,
                              summarized_state={"declared_worth": WORTH})
    db_session.add(origin)
    db_session.commit()
    plan = MasterPlan(start_date=datetime(2026, 1, 1), duration_years=5.0, target_date=datetime(2031, 1, 1),
                      user_id=USER, status="active", is_active=True, version_label="V1",
                      linked_genesis_session_id=origin.id,
                      structure_json={"vision_statement": "Financial freedom through IP", "primary_mechanism": "IP"})
    db_session.add(plan)
    db_session.commit()
    db_session.refresh(plan)
    o1 = layer.create_objective(db_session, user_id=USER, masterplan_id=plan.id, name="Platform Enablement")
    o2 = layer.create_objective(db_session, user_id=USER, masterplan_id=plan.id, name="Partnership Development")
    p1 = layer.create_phase(db_session, user_id=USER, masterplan_id=plan.id, name="Foundation Building", ordinal=1)
    p2 = layer.create_phase(db_session, user_id=USER, masterplan_id=plan.id, name="Old Phase", ordinal=2)
    ip = layer.create_strategy(db_session, user_id=USER, masterplan_id=plan.id, name="Build Intellectual Property",
                               objective_id=o1["id"], phase_id=p1["id"], origin="emergent")
    pub = layer.create_strategy(db_session, user_id=USER, masterplan_id=plan.id, name="Partner outreach",
                                objective_id=o2["id"], phase_id=p2["id"])
    done = layer.create_strategy(db_session, user_id=USER, masterplan_id=plan.id, name="Prototype",
                                 objective_id=o2["id"], origin="emergent")
    layer.conclude_strategy(db_session, strategy_id=done["id"], outcome="worked")
    goal = Goal(user_id=USER, name="Financial Freedom")
    work = Work(user_id=USER, name="Nodus", kind="software", summary="a language", role="author", status="active",
                provenance="stated")
    db_session.add_all([goal, work])
    db_session.commit()
    db_session.add_all([GoalObjective(goal_id=goal.id, objective_id=o1["id"]),
                        GoalObjective(goal_id=goal.id, objective_id=o2["id"]),
                        WorkObjective(work_id=work.id, objective_id=o1["id"])])
    tasks = {
        "open_ip": Task(name="Write the book", user_id=USER, status="pending", masterplan_id=plan.id,
                        strategy_id=ip["id"], phase_id=p1["id"], priority="medium"),
        "done_ip": Task(name="Chapter one", user_id=USER, status="completed", masterplan_id=plan.id,
                        strategy_id=ip["id"], phase_id=p1["id"], priority="medium"),
        "open_pub": Task(name="Email partners", user_id=USER, status="pending", masterplan_id=plan.id,
                         strategy_id=pub["id"], phase_id=p2["id"], priority="medium"),
        "loose": Task(name="Loose end", user_id=USER, status="pending", masterplan_id=plan.id, priority="medium"),
        "under_done": Task(name="Prototype leftovers", user_id=USER, status="pending", masterplan_id=plan.id,
                           strategy_id=done["id"], priority="medium"),
    }
    db_session.add_all(tasks.values())
    db_session.commit()
    return {"plan": plan, "o1": o1["id"], "o2": o2["id"], "p1": p1["id"], "ip": ip["id"], "pub": pub["id"],
            "done": done["id"], "goal": goal.id, "work": work.id, "tasks": {k: t.id for k, t in tasks.items()}}


DRAFT = {
    "time_horizon_years": 5,
    "vision_statement": "Financial freedom through IP and creators",
    "core_domains": [{"name": "Platform Enablement", "intent": "kept"},
                     {"name": "Creator Platforms", "intent": "new"}],
    "phases": [{"name": "Foundation Building", "duration_months": 12}, {"name": "Scale", "duration_months": 24}],
}


def _revise_session(db, old_plan, draft=DRAFT):
    session = start_revise(db, plan=old_plan, user_id=USER)
    session.synthesis_ready = True
    session.draft_json = draft
    db.commit()
    return session


def _task(db, tid):
    db.expire_all()
    return db.query(Task).filter(Task.id == tid).one()


def test_revise_opens_a_genesis_session_seeded_from_the_plan(db_session, old):
    session = start_revise(db_session, plan=old["plan"], user_id=USER)
    assert session.revises_plan_id == old["plan"].id and session.status == "active"
    state = session.summarized_state
    assert state["inferred_domains"] == ["Platform Enablement", "Partnership Development"]
    assert state["vision_summary"] == "Financial freedom through IP"
    # Worth carried with its verification (decision 7); what was never verified does not come along.
    assert [w["label"] for w in state["declared_worth"]] == ["Nodus"]
    [opening] = session.transcript
    assert opening["role"] == "assistant" and "Build Intellectual Property" in opening["content"]
    assert "Nodus" in opening["content"]
    # Asking again returns the same conversation.
    assert start_revise(db_session, plan=old["plan"], user_id=USER).id == session.id


def test_an_open_conversation_is_not_turned_into_a_revise(db_session, old):
    db_session.add(GenesisSessionDB(user_id=USER, status="active",
                                    transcript=[{"role": "user", "content": "my new idea"}]))
    db_session.commit()
    with pytest.raises(ReviseRefused) as err:
        start_revise(db_session, plan=old["plan"], user_id=USER)
    assert err.value.error == "genesis_session_open"


def test_preview_matches_kept_objectives_by_name(db_session, old):
    p = preview(db_session, old_plan=old["plan"], draft=DRAFT)
    kept = {o["name"]: o["kept_as"] for o in p["objectives"]}
    assert kept == {"Platform Enablement": "Platform Enablement", "Partnership Development": None}
    assert {o["name"]: o["goal_links"] for o in p["objectives"]} == {
        "Platform Enablement": 1, "Partnership Development": 1}
    # Live strategies only: the concluded one is history.
    assert {s["name"] for s in p["strategies"]} == {"Build Intellectual Property", "Partner outreach"}


def test_a_strategy_under_a_dropped_objective_refuses_the_lock_and_nothing_is_locked(db_session, old):
    session = _revise_session(db_session, old["plan"])
    plans_before = db_session.query(MasterPlan).count()
    with pytest.raises(ReviseRefused) as err:
        create_masterplan_from_genesis(session.id, DRAFT, db_session, user_id=str(USER))
    assert err.value.error == "revise_needs_decisions"
    assert [s["name"] for s in err.value.detail["unanswered"]] == ["Partner outreach"]
    db_session.expire_all()
    assert db_session.query(MasterPlan).count() == plans_before
    assert db_session.query(GenesisSessionDB).get(session.id).status == "active"


def test_choices_are_checked_against_the_new_version(db_session, old):
    with pytest.raises(ReviseRefused, match="not an objective of the new version"):
        resolve(db_session, old_plan=old["plan"], draft=DRAFT, choices={"strategies": {old["pub"]: "Nowhere"}})
    with pytest.raises(ReviseRefused, match="cannot both be kept"):
        resolve(db_session, old_plan=old["plan"], draft=DRAFT,
                choices={"objectives": {old["o2"]: "Platform Enablement"}})
    with pytest.raises(ReviseRefused, match="not a live strategy"):
        resolve(db_session, old_plan=old["plan"], draft=DRAFT, choices={"strategies": {old["done"]: "displace"}})


def test_the_lock_carries_forward_what_the_new_version_keeps(db_session, old):
    session = _revise_session(db_session, old["plan"])
    new = create_masterplan_from_genesis(session.id, DRAFT, db_session, user_id=str(USER), revise={
        "strategies": {old["pub"]: "Creator Platforms"}, "reason": "Creators, not partners"})
    result = new.revise_result
    assert result["objectives_kept"] == 1 and result["objectives_retired"] == 1
    assert result["strategies_carried"] == 2 and result["goal_links_moved"] == 1 and result["work_links_moved"] == 1
    assert result["tasks_moved"] == 3  # the two open strategy tasks and the loose one

    db_session.expire_all()
    old_plan = db_session.query(MasterPlan).get(old["plan"].id)
    new_plan = db_session.query(MasterPlan).get(new.id)
    assert new_plan.is_active and new_plan.status == "active" and not old_plan.is_active
    assert new_plan.parent_id == old_plan.id

    objectives = {o.name: o for o in db_session.query(PlanObjective).filter(PlanObjective.masterplan_id == new.id)}
    kept, added = objectives["Platform Enablement"], objectives["Creator Platforms"]
    assert kept.carried_from_id == old["o1"] and added.carried_from_id is None
    # Live links follow the copy; the retired objective keeps its own, on the old version.
    assert {g.objective_id for g in db_session.query(GoalObjective)} == {kept.id, old["o2"]}
    assert db_session.query(WorkObjective).one().objective_id == kept.id

    ip = db_session.query(PlanStrategy).get(old["ip"])
    pub = db_session.query(PlanStrategy).get(old["pub"])
    done = db_session.query(PlanStrategy).get(old["done"])
    assert ip.masterplan_id == new.id and ip.objective_id == kept.id
    assert pub.masterplan_id == new.id and pub.objective_id == added.id
    assert done.masterplan_id == old_plan.id  # history stays where it happened
    # A phase with a counterpart by name follows it; one the new version dropped leaves the strategy unscheduled.
    new_foundation = next(p for p in layer.list_phases(db_session, masterplan_id=new.id)
                          if p["name"] == "Foundation Building")
    assert ip.phase_id == new_foundation["id"] and pub.phase_id is None

    t = old["tasks"]
    assert _task(db_session, t["open_ip"]).masterplan_id == new.id
    assert _task(db_session, t["open_ip"]).phase_id == new_foundation["id"]
    assert _task(db_session, t["open_pub"]).masterplan_id == new.id
    assert _task(db_session, t["loose"]).masterplan_id == new.id
    assert _task(db_session, t["done_ip"]).masterplan_id == old_plan.id
    assert _task(db_session, t["under_done"]).masterplan_id == old_plan.id

    [on_old] = refinements.list_refinements(db_session, masterplan_id=old_plan.id)
    [on_new] = refinements.list_refinements(db_session, masterplan_id=new.id)
    assert on_old["kind"] == on_new["kind"] == "revise"
    assert on_old["reason"] == "Creators, not partners" and on_old["evidence"]["new_plan_id"] == new.id
    kinds = [c["kind"] for c in on_old["changes"]]
    assert kinds.count("objective_kept") == 1 and kinds.count("objective_retired") == 1
    assert kinds.count("objective_added") == 1 and kinds.count("strategy_carried") == 2


def test_a_strategy_set_aside_stays_behind_and_its_open_task_comes_forward_loose(db_session, old):
    session = _revise_session(db_session, old["plan"])
    new = create_masterplan_from_genesis(session.id, DRAFT, db_session, user_id=str(USER),
                                         revise={"strategies": {old["pub"]: "displace"}})
    assert new.revise_result["strategies_set_aside"] == 1 and new.revise_result["strategies_carried"] == 1
    db_session.expire_all()
    pub = db_session.query(PlanStrategy).get(old["pub"])
    assert pub.status == "displaced" and pub.masterplan_id == old["plan"].id
    moved = _task(db_session, old["tasks"]["open_pub"])
    assert moved.masterplan_id == new.id and moved.strategy_id is None


def test_a_renamed_objective_is_kept_by_the_owners_choice(db_session, old):
    draft = dict(DRAFT, core_domains=[{"name": "Platform Enablement"}, {"name": "Strategic Partnerships"}])
    session = _revise_session(db_session, old["plan"], draft)
    new = create_masterplan_from_genesis(session.id, draft, db_session, user_id=str(USER),
                                         revise={"objectives": {old["o2"]: "Strategic Partnerships"}})
    assert new.revise_result["objectives_kept"] == 2 and new.revise_result["objectives_retired"] == 0
    db_session.expire_all()
    renamed = db_session.query(PlanObjective).filter(PlanObjective.carried_from_id == old["o2"]).one()
    assert renamed.name == "Strategic Partnerships" and renamed.masterplan_id == new.id
    assert db_session.query(PlanStrategy).get(old["pub"]).objective_id == renamed.id


def _as_user(app, user_id):
    from AINDY.services.auth_service import get_current_user

    app.dependency_overrides[get_current_user] = lambda: {"sub": str(user_id), "is_admin": False}


def test_the_preview_is_read_over_http_and_only_by_the_owner(client, app, db_session, old):
    session = _revise_session(db_session, old["plan"])
    # The session read says which plan it revises, so the page can show the carry before the lock.
    from apps.masterplan.flows.masterplan_flows import genesis_session_get_node

    got = genesis_session_get_node({"session_id": session.id}, {"db": db_session, "user_id": str(USER)})
    assert got.get("status") == "SUCCESS", got
    assert got["output_patch"]["genesis_session_get_result"]["revises_plan_id"] == old["plan"].id
    _as_user(app, USER)
    r = client.get(f"/apps/genesis/revise/{session.id}")
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["revises_plan_id"] == old["plan"].id
    assert body["new_objectives"] == ["Platform Enablement", "Creator Platforms"]
    _as_user(app, uuid.uuid4())
    assert client.get(f"/apps/genesis/revise/{session.id}").status_code == 404


def test_a_session_that_revises_nothing_has_no_preview(client, app, db_session, old):
    plain = GenesisSessionDB(user_id=USER, status="active")
    db_session.add(plain)
    db_session.commit()
    _as_user(app, USER)
    assert client.get(f"/apps/genesis/revise/{plain.id}").status_code == 404


def test_the_two_plan_tables_can_still_be_dropped_in_order(db_session):
    """genesis_sessions.revises_plan_id and master_plans.linked_genesis_session_id point at each other. Unless one key
    is named and added after both tables, SQLAlchemy cannot order them, and `drop_all` raises CircularDependencyError
    (the Nodus VM integration teardown, 2026-12-22)."""
    import warnings

    from sqlalchemy import exc as sa_exc

    from AINDY.db.database import Base

    with warnings.catch_warnings():
        warnings.simplefilter("error", sa_exc.SAWarning)
        names = [t.name for t in Base.metadata.sorted_tables]
    assert "master_plans" in names and "genesis_sessions" in names
    fk = next(iter(GenesisSessionDB.__table__.c.revises_plan_id.foreign_keys))
    assert fk.use_alter and fk.name == "genesis_sessions_revises_plan_id_fkey"
