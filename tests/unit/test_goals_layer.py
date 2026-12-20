"""GOALS_LAYER_SPEC phase A: a goal's progress follows from its measure (decided 2026-11-09).

anchor → the anchor resolver; objectives → the linked objectives' attainment; declared → no number. Keyword-overlap
progress is retired (decision 3), and only a measured goal may override the loop's next action (decision 4). Nothing
is manufactured: an unmeasured goal reads None, never 0.
"""
from __future__ import annotations

import uuid

import pytest

from apps.masterplan.services import goal_service as gs

pytestmark = pytest.mark.app_profile


@pytest.fixture
def owner():
    return str(uuid.uuid4())


@pytest.fixture
def anchor_job(monkeypatch):
    """The analytics anchor resolver, swapped for a controllable one."""
    import AINDY.platform_layer.registry as registry

    answers = {"value": {"supported": True, "attainment_pct": 0.25, "value": 250000.0, "reason": None}}
    real_get_job = registry.get_job

    def get_job(name):
        if name == "analytics.resolve_goal_attainment":
            return lambda db, **kw: answers["value"]
        return real_get_job(name)

    monkeypatch.setattr(registry, "get_job", get_job)
    return answers


def test_a_declared_goal_has_no_number_and_is_not_measured(db_session, owner):
    goal = gs.create_goal(db_session, user_id=owner, name="Positive feedback from users and stakeholders",
                          source="success_criterion", measure="declared")
    assert goal["progress"] is None and goal["measured"] is False and goal["measure"] == "declared"


def test_an_anchor_goal_reads_the_resolver_and_says_when_nothing_measures_it(db_session, owner, anchor_job):
    goal = gs.create_goal(db_session, user_id=owner, name="Financial Freedom", source="anchor", measure="anchor",
                          target_value=1_000_000, unit="USD")
    assert goal["progress"] == 0.25 and goal["measured"] is True

    anchor_job["value"] = {"supported": False, "attainment_pct": None, "reason": "no_value"}
    refreshed = gs.refresh_goal_states(db_session, owner)
    assert refreshed[0]["progress"] is None and refreshed[0]["measured"] is False  # unmeasured, never 0


def test_an_objectives_goal_averages_its_linked_objectives(db_session, owner, monkeypatch):
    from apps.masterplan.services import phase_advance
    from apps.masterplan.strategy_layer import PlanObjective

    a, b, c = (PlanObjective(masterplan_id=9101, user_id=uuid.UUID(owner), name=n, ordinal=i)
               for i, n in enumerate(("Ethical AI Framework", "Platform Enablement", "Partnerships")))
    db_session.add_all([a, b, c])
    db_session.commit()
    monkeypatch.setattr(phase_advance, "objective_attainment", lambda db, masterplan_id, user_id: {"objectives": [
        {"id": a.id, "attainment_pct": 0.4}, {"id": b.id, "attainment_pct": 0.8}, {"id": c.id, "attainment_pct": 0.1},
    ]})
    goal = gs.create_goal(db_session, user_id=owner, name="Widely adopted ethical AI framework",
                          source="success_criterion", measure="objectives", objective_ids=[a.id, b.id])
    assert goal["progress"] == 0.6  # the two linked, not the third

    monkeypatch.setattr(phase_advance, "objective_attainment", lambda db, masterplan_id, user_id: {"objectives": [
        {"id": a.id, "attainment_pct": None}, {"id": b.id, "attainment_pct": None}]})
    assert gs.refresh_goal_states(db_session, owner)[0]["progress"] is None  # no work planned: unmeasured


def test_a_measured_goal_completes_and_a_declared_one_never_does_by_itself(db_session, owner, anchor_job, monkeypatch):
    events = []
    monkeypatch.setattr(gs, "emit_event", lambda event_type, payload: events.append(payload))
    gs.create_goal(db_session, user_id=owner, name="Declared one", measure="declared")
    anchor_job["value"] = {"supported": True, "attainment_pct": 0.5, "value": 50.0, "reason": None}
    gs.create_goal(db_session, user_id=owner, name="Anchor", source="anchor", measure="anchor",
                   target_value=100, unit="USD")
    anchor_job["value"] = {"supported": True, "attainment_pct": 1.0, "value": 100.0, "reason": None}
    remaining = gs.refresh_goal_states(db_session, owner)
    assert [g["name"] for g in remaining] == ["Declared one"]  # the anchor completed and left the active list
    assert events and events[0]["status"] == "completed"


def test_an_execution_no_longer_nudges_progress_by_keywords(db_session, owner):
    gs.create_goal(db_session, user_id=owner, name="Deploy enabling platforms", measure="declared", priority=0.9)
    after = gs.update_goals_from_execution(
        db_session, user_id=owner, workflow_type="deploy",
        execution_result={"task_result": "Deploy enabling platforms: done"}, success=True)
    assert after[0]["progress"] is None and after[0]["recent_actions"] == []


def test_ranking_reads_an_unmeasured_gap_as_neither_done_nor_untouched(db_session, owner):
    gs.create_goal(db_session, user_id=owner, name="Declared", measure="declared", priority=0.5)
    ranked = gs.rank_goals(db_session, owner)
    assert ranked[0]["progress_gap"] == gs.UNMEASURED_GAP


def test_bad_measure_or_source_is_refused(db_session, owner):
    with pytest.raises(ValueError):
        gs.create_goal(db_session, user_id=owner, name="x", measure="keywords")
    with pytest.raises(ValueError):
        gs.create_goal(db_session, user_id=owner, name="x", source="guessed")


def test_a_strategy_serves_the_goals_its_objective_is_linked_to(db_session, owner):
    """GOALS_LAYER_SPEC §11.1: task → strategy → objective → goal; no words read. Only the person's active goals."""
    from apps.masterplan.strategy_layer import PlanObjective, PlanStrategy

    uid = uuid.UUID(owner)
    enabling = PlanObjective(masterplan_id=9103, user_id=uid, name="Platform Enablement", ordinal=1)
    ethics = PlanObjective(masterplan_id=9103, user_id=uid, name="Ethical AI Framework", ordinal=2)
    db_session.add_all([enabling, ethics])
    db_session.commit()
    ship = PlanStrategy(masterplan_id=9103, user_id=uid, objective_id=enabling.id, name="Ship the runtime")
    write = PlanStrategy(masterplan_id=9103, user_id=uid, objective_id=ethics.id, name="Write the laws")
    db_session.add_all([ship, write])
    db_session.commit()
    platforms = gs.create_goal(db_session, user_id=owner, name="Successful deployment of enabling platforms",
                               measure="objectives", objective_ids=[enabling.id])
    money = gs.create_goal(db_session, user_id=owner, name="Financial Freedom", measure="anchor",
                           target_value=1_000_000, unit="USD", objective_ids=[enabling.id])

    served = gs.goals_served_by_strategies(db_session, owner, {ship.id, write.id, "no-such-strategy"})
    assert set(served) == {ship.id} and set(served[ship.id]) == {platforms["id"], money["id"]}
    assert gs.goals_served_by_strategies(db_session, str(uuid.uuid4()), {ship.id}) == {}  # someone else's goals


def test_the_keyword_alignment_is_gone():
    """Retired 2026-12-20 (§11.1): it read 0.00 in all 81 loop decisions of the 14 days before."""
    from AINDY.platform_layer.registry import get_job

    assert not hasattr(gs, "calculate_goal_alignment")
    assert get_job("goals.calculate_alignment") is None


def test_an_anchor_with_nothing_recorded_reads_unmeasured_not_zero(db_session, owner, anchor_job):
    """Live 2026-11-09: the USD resolver reported 0 (freelance revenue has never held a row) and the goal read 0.000."""
    anchor_job["value"] = {"supported": True, "attainment_pct": 0.0, "value": 0.0, "reason": None}
    goal = gs.create_goal(db_session, user_id=owner, name="Financial Freedom", source="anchor", measure="anchor",
                          target_value=1_000_000, unit="USD")
    assert goal["progress"] is None and goal["measured"] is False


def test_an_objectives_goal_at_100_percent_stays_active(db_session, owner, monkeypatch):
    """Owner 2026-11-09: one finished task under Partnership Development read 100% and completed the goal."""
    from apps.masterplan.services import phase_advance
    from apps.masterplan.strategy_layer import PlanObjective

    objective = PlanObjective(masterplan_id=9102, user_id=uuid.UUID(owner), name="Partnership Development", ordinal=1)
    db_session.add(objective)
    db_session.commit()
    monkeypatch.setattr(phase_advance, "objective_attainment",
                        lambda db, masterplan_id, user_id: {"objectives": [{"id": objective.id, "attainment_pct": 1.0}]})
    goal = gs.create_goal(db_session, user_id=owner, name="Formation of strategic partnerships",
                          source="success_criterion", measure="objectives", objective_ids=[objective.id])
    assert goal["progress"] == 1.0 and goal["status"] == "active"
    assert [g["name"] for g in gs.refresh_goal_states(db_session, owner)] == ["Formation of strategic partnerships"]

