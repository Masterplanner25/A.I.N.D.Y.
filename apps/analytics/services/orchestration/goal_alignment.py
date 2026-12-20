"""Goal alignment from links, after the loop picks its task (GOALS_LAYER_SPEC §11.1, owner 2026-12-20).

A task serves a goal when the task's strategy serves an objective the goal is linked to. No words are read: the keyword
overlap this replaced compared the decision engine's generic next-action sentence with the goals' names, before any
task was chosen, and read 0.00 in all 81 loop decisions of the 14 days to 2026-12-20.

Two things, both in `run_loop`:
- `flag_unserved_top_goal`, before the task is chosen: a measured top goal ranked at OVERRIDE_PRIORITY or more that NO
  open task serves turns the decision into `review_plan`, titled with the gap. It replaces the engine's "realign work"
  override, which fired on low keyword overlap.
- `record_alignment`, after: the chosen task's alignment (for `reprioritize_tasks`, the share of the reprioritized
  tasks that serve a goal) and the goal it serves.

It records and flags; it never changes which task is picked (decision 3: no steering). The links are read through the
masterplan job `goals.served_by_strategies`: no cross-app import.
"""
from __future__ import annotations

import logging
from AINDY.platform_layer.registry import get_job

logger = logging.getLogger(__name__)

# Decision 4 (2026-11-09): only a measured goal ranked this high may override the next action.
OVERRIDE_PRIORITY = 0.70


def served_goals_by_task(db, user_id, tasks) -> dict[str, list[str]]:
    """``{str(task_id): [goal_id, ...]}`` for the given task rows, from their strategies. Keyed by string: the task
    graph hands back ids as strings, the rows as ints. Best-effort: ``{}`` on any failure, which reads as "serves
    nothing" and never breaks the loop."""
    by_task = {str(task.id): str(task.strategy_id) for task in tasks or [] if getattr(task, "strategy_id", None)}
    if not by_task:
        return {}
    lookup = get_job("goals.served_by_strategies")
    if lookup is None:
        return {}
    try:
        served = lookup(db, str(user_id), set(by_task.values())) or {}
    except Exception as exc:
        logger.warning("[InfinityLoop] goal links unavailable for %s: %s", user_id, exc)
        return {}
    return {task_id: list(served.get(strategy_id) or []) for task_id, strategy_id in by_task.items()}


def flag_unserved_top_goal(decision_type: str, payload: dict, goals: list[dict], served: dict) -> tuple[str, dict]:
    """A measured top goal at OVERRIDE_PRIORITY or more that no open task serves → `review_plan` naming it."""
    if not goals:
        return decision_type, payload
    top = goals[0]
    if float(top.get("ranked_priority") or 0.0) < OVERRIDE_PRIORITY or not top.get("measured", False):
        return decision_type, payload
    top_id = str(top.get("id"))
    if any(top_id in goal_ids for goal_ids in served.values()):
        return decision_type, payload
    name = top.get("name")
    payload = {
        **payload,
        "goal_adjustment": {"reason": "no_open_task_serves_goal", "goal_id": top.get("id"), "goal_name": name},
        "next_action": {
            "type": "review_plan",
            "title": f"No open task serves {name}",
            "suggested_goal": (f"Link {name} to an objective, or plan work under an objective it is linked to"),
            "goal_id": top.get("id"),
        },
    }
    return "review_plan", payload


def record_alignment(payload: dict, goals: list[dict], served: dict) -> dict:
    """Write the chosen task's alignment into the payload: the ranked priority of the highest-ranked goal it serves,
    0 when it serves none. For several tasks (reprioritize), the share that serve a goal, with the best goal named."""
    next_action = dict(payload.get("next_action") or {})
    task_ids = next_action.get("task_ids") or ([next_action["task_id"]] if next_action.get("task_id") else [])
    if not goals or not task_ids:
        return payload
    rank = {str(goal.get("id")): goal for goal in goals}

    def best_goal(task_id):
        candidates = [rank[gid] for gid in served.get(str(task_id)) or [] if gid in rank]
        return max(candidates, key=lambda g: float(g.get("ranked_priority") or 0.0)) if candidates else None

    bests = [best_goal(task_id) for task_id in task_ids]
    serving = [goal for goal in bests if goal is not None]
    top = max(serving, key=lambda g: float(g.get("ranked_priority") or 0.0)) if serving else None
    if len(task_ids) == 1:
        score = float(top.get("ranked_priority") or 0.0) if top else 0.0
    else:
        score = len(serving) / len(task_ids)
    score = round(min(1.0, score), 4)
    alignment = {"status": "aligned" if top else "serves_no_goal", "score": score}
    if top:
        alignment.update(goal_id=top.get("id"), goal_name=top.get("name"))
    next_action["goal_alignment"] = alignment
    summary = {**(payload.get("goal_summary") or {}), "goal_alignment": score}
    return {**payload, "next_action": next_action, "goal_summary": summary}
