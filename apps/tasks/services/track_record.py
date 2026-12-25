"""Track record: how estimates compared with timed work (SELF_TRUST_CALIBRATION_SPEC §5, decisions taken 2026-12-24).

Two records, never merged: **the person's** estimates (`estimate_source = "person"`) and **the agent's**
(`agent_estimate_hours`, kept even after the person gives their own). Each is a sentence, not a score: the median of
`actual / estimated` over the last 20 completed, timed tasks, and the middle half of them. Nothing is said below 10.
Where a task has both, which was closer.

A mirror, never the score: nothing that scores, ranks or measures goals reads this (a test holds the list).

**The unit trap** (§5.1): `Task.duration` and `agent_estimate_hours` are HOURS, `Task.time_spent` is SECONDS. They
meet only in `_actual_hours`, once.
"""
from __future__ import annotations

import math
import statistics
import uuid
from typing import Any

from apps.tasks.models import Task

SECONDS_PER_HOUR = 3600.0
WINDOW = 20
SHOWN_FROM = 10


def _actual_hours(task: Task) -> float:
    return float(task.time_spent or 0) / SECONDS_PER_HOUR


def _timed_completed(db, user_id: Any) -> list[Task]:
    uid = user_id if isinstance(user_id, uuid.UUID) else uuid.UUID(str(user_id))
    return (db.query(Task).filter(Task.user_id == uid, Task.status == "completed", Task.time_spent > 0)
            .order_by(Task.end_time.desc().nullslast(), Task.id.desc()).all())


def _person_estimate(task: Task) -> float | None:
    hours = float(task.duration or 0)
    return hours if task.estimate_source == "person" and hours > 0 else None


def _agent_estimate(task: Task) -> float | None:
    hours = float(task.agent_estimate_hours or 0)
    return hours if hours > 0 else None


def _summary(ratios: list[float], who: str) -> dict[str, Any]:
    n = len(ratios)
    out: dict[str, Any] = {"pairs": n, "needed": SHOWN_FROM, "shown": n >= SHOWN_FROM,
                           "median": None, "low": None, "high": None}
    owner = "your estimate" if who == "person" else "the agent's estimate"
    if n < SHOWN_FROM:
        out["sentence"] = f"{n} of {SHOWN_FROM} timed tasks with {owner} needed before this says anything."
        return out
    median = statistics.median(ratios)
    low, _, high = statistics.quantiles(ratios, n=4, method="inclusive")
    out.update(median=round(median, 2), low=round(low, 2), high=round(high, 2))
    subject = "Your estimates" if who == "person" else "The agent's estimates"
    whose = "you" if who == "person" else "it"
    out["sentence"] = (f"{subject}: tasks took about {median:.1f}× what {whose} estimated (median of the last {n}; "
                       f"most between {low:.1f}× and {high:.1f}×).")
    return out


def effort(db, user_id: Any) -> dict[str, Any]:
    """The person's record, the agent's, and which was closer where both estimated."""
    tasks = _timed_completed(db, user_id)
    person = [(_actual_hours(t) / e) for t in tasks if (e := _person_estimate(t))][:WINDOW]
    agent = [(_actual_hours(t) / e) for t in tasks if (e := _agent_estimate(t))][:WINDOW]
    both = [(t, p, a) for t in tasks if (p := _person_estimate(t)) and (a := _agent_estimate(t))][:WINDOW]
    yours = sum(1 for t, p, a in both if abs(math.log(_actual_hours(t) / p)) < abs(math.log(_actual_hours(t) / a)))
    theirs = sum(1 for t, p, a in both if abs(math.log(_actual_hours(t) / a)) < abs(math.log(_actual_hours(t) / p)))
    closer: dict[str, Any] = {"pairs": len(both), "yours": yours, "agent": theirs, "shown": len(both) >= SHOWN_FROM}
    closer["sentence"] = (f"Where you both estimated, yours was closer on {yours} of the last {len(both)}"
                          f" and the agent's on {theirs}." if closer["shown"] else None)
    return {"person": _summary(person, "person"), "agent": _summary(agent, "agent"), "closer": closer}


def planner_context(db, user_id: Any) -> dict[str, Any]:
    """The planner's lines (decision 5), only once a record shows: the person's, so the agent can plan with how long
    work actually takes them, and the agent's own, so it can correct its estimates."""
    record = effort(db, user_id)
    lines = []
    person, agent = record["person"], record["agent"]
    if person["shown"]:
        lines.append(f"- The user's own estimates have run about {person['median']:.1f}× of what they set "
                     f"(last {person['pairs']} timed tasks).")
    if agent["shown"]:
        lines.append(f"- Your estimated_hours on tasks you created have run about {agent['median']:.1f}× of the "
                     f"timed work (last {agent['pairs']}): estimate accordingly.")
    if not lines:
        return {"block": ""}
    return {"block": "TRACK RECORD (estimates against timed work)\n" + "\n".join(lines)}
