"""GOALS_LAYER_SPEC §11.1 (owner, 2026-12-20): the loop's goal alignment comes from links, after the task is chosen.

Alignment used to be keyword overlap between the decision engine's generic next-action sentence and the goals' names,
computed before any task was picked; it read 0.00 in all 81 loop decisions of the 14 days to 2026-12-20. Now a task
serves a goal when its strategy serves an objective linked to the goal. The loop records alignment and flags a measured
top goal no open task serves; it never changes which task is picked (decision 3).
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from apps.analytics.services.orchestration import goal_alignment as ga

pytestmark = pytest.mark.app_profile

MONEY = {"id": "g-money", "name": "Financial Freedom", "ranked_priority": 0.705, "measured": True}
PLATFORMS = {"id": "g-platforms", "name": "Successful deployment of enabling platforms", "ranked_priority": 0.48,
             "measured": True}


def _continue(task_id=7):
    return {"next_action": {"type": "continue_highest_priority_task", "title": "Continue task: X", "task_id": task_id}}


def test_a_measured_top_goal_no_open_task_serves_becomes_the_decision():
    decision, payload = ga.flag_unserved_top_goal("continue_highest_priority_task", _continue(),
                                                  [MONEY, PLATFORMS], {"7": ["g-platforms"]})
    assert decision == "review_plan"
    assert payload["next_action"]["title"] == "No open task serves Financial Freedom"
    assert payload["goal_adjustment"]["reason"] == "no_open_task_serves_goal"


@pytest.mark.parametrize("top, served", [
    (MONEY, {"7": ["g-money"]}),                                # an open task serves it
    ({**MONEY, "measured": False}, {}),                         # unmeasured: decision 4
    ({**MONEY, "ranked_priority": 0.555}, {}),                  # below the override's 0.70
])
def test_no_flag_when_served_unmeasured_or_below_the_bar(top, served):
    decision, payload = ga.flag_unserved_top_goal("continue_highest_priority_task", _continue(), [top], served)
    assert decision == "continue_highest_priority_task" and "goal_adjustment" not in payload


def test_the_chosen_task_records_the_highest_ranked_goal_it_serves():
    payload = ga.record_alignment(_continue(7), [MONEY, PLATFORMS], {"7": ["g-platforms", "g-money"]})
    assert payload["next_action"]["goal_alignment"] == {"status": "aligned", "score": 0.705, "goal_id": "g-money",
                                                        "goal_name": "Financial Freedom"}
    assert payload["goal_summary"]["goal_alignment"] == 0.705


def test_a_task_serving_no_goal_reads_zero_and_says_so():
    payload = ga.record_alignment(_continue(7), [MONEY], {})
    assert payload["next_action"]["goal_alignment"] == {"status": "serves_no_goal", "score": 0.0}


def test_reprioritized_tasks_read_the_share_that_serve_a_goal():
    payload = {"next_action": {"type": "reprioritize_tasks", "task_ids": [1, 2, 3, 4]}}
    payload = ga.record_alignment(payload, [MONEY, PLATFORMS], {"1": ["g-platforms"], "3": ["g-platforms"]})
    assert payload["next_action"]["goal_alignment"]["score"] == 0.5
    assert payload["next_action"]["goal_alignment"]["goal_name"] == PLATFORMS["name"]


def test_tasks_map_to_goals_through_their_strategies(monkeypatch):
    asked = {}

    def lookup(db, user_id, strategy_ids):
        asked["ids"] = set(strategy_ids)
        return {"st-1": ["g-platforms"]}

    monkeypatch.setattr(ga, "get_job", lambda name: lookup if name == "goals.served_by_strategies" else None)
    tasks = [SimpleNamespace(id=7, strategy_id="st-1"), SimpleNamespace(id=8, strategy_id="st-2"),
             SimpleNamespace(id=9, strategy_id=None)]
    assert ga.served_goals_by_task(None, "u", tasks) == {"7": ["g-platforms"], "8": []}
    assert asked["ids"] == {"st-1", "st-2"}


def test_a_failing_link_lookup_reads_as_serving_nothing(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("db down")

    monkeypatch.setattr(ga, "get_job", lambda name: boom)
    assert ga.served_goals_by_task(None, "u", [SimpleNamespace(id=1, strategy_id="s")]) == {}


def test_the_engine_no_longer_overrides_on_words():
    from apps.analytics.services.reasoning import decision_engine as engine

    decision, payload = engine._apply_goal_weighting(
        "continue_highest_priority_task", {"next_action": {"title": "Continue the highest-priority task"}},
        goals=[MONEY])
    assert decision == "continue_highest_priority_task"
    assert payload["goal_summary"]["top_goal"]["name"] == "Financial Freedom"
