"""Goal check-ins (GOALS_LAYER_SPEC §11.2, owner 2026-12-20).

An anchor goal that nothing in A.I.N.D.Y. measures (Financial Freedom is USD, and no domain records revenue: lead-finding
is parked and Freelance has never held a row) is measured by the person. They record the amount earned or lost since
the last check-in; the goal's value is the sum. A goal with a cadence (weekly or monthly) is due when nothing was
recorded in the current week (Monday start) or calendar month, and the person is emailed once per due period.

Nothing is manufactured: a missed check-in records nothing, and the goal reads "no check-in yet" until the first one.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import func

from apps._shared.environment import outward_job
from apps.masterplan.goals import Goal, GoalCheckIn

logger = logging.getLogger(__name__)

CADENCES = ("weekly", "monthly")
RECENT = 6  # check-ins shown with the goal


def _today() -> date:
    return datetime.now(timezone.utc).date()


def period_key(cadence: str, day: date) -> str:
    """The period a day falls in: "2026-W51" (ISO week, Monday start) or "2026-12"."""
    if cadence == "weekly":
        year, week, _ = day.isocalendar()
        return f"{year}-W{week:02d}"
    return f"{day.year}-{day.month:02d}"


def period_start(cadence: str, day: date) -> date:
    return day - timedelta(days=day.weekday()) if cadence == "weekly" else day.replace(day=1)


def clean_cadence(value: Any) -> str | None:
    """"weekly" | "monthly" | None (off). Anything else is refused."""
    if value is None or str(value).strip().lower() in ("", "none", "off"):
        return None
    cadence = str(value).strip().lower()
    if cadence not in CADENCES:
        raise ValueError(f"check_in_cadence must be one of: {', '.join(CADENCES)}, or none")
    return cadence


def total(db, goal: Goal) -> tuple[float, int]:
    """The sum of a goal's check-ins and how many there are."""
    amount, count = (db.query(func.coalesce(func.sum(GoalCheckIn.amount), 0.0), func.count(GoalCheckIn.id))
                     .filter(GoalCheckIn.goal_id == goal.id).one())
    return float(amount or 0.0), int(count or 0)


def is_due(db, goal: Goal, today: date | None = None) -> bool:
    if goal.status != "active" or goal.check_in_cadence not in CADENCES:
        return False
    today = today or _today()
    start = period_start(goal.check_in_cadence, today)
    recorded = (db.query(GoalCheckIn.id)
                .filter(GoalCheckIn.goal_id == goal.id, GoalCheckIn.created_at >= datetime(
                    start.year, start.month, start.day, tzinfo=timezone.utc))
                .first())
    return recorded is None


def summary(db, goal: Goal) -> dict[str, Any] | None:
    """What the Goals panel and the planner show about a goal's check-ins; None for a goal without a cadence and none
    recorded."""
    amount, count = total(db, goal)
    if goal.check_in_cadence is None and count == 0:
        return None
    rows = (db.query(GoalCheckIn).filter(GoalCheckIn.goal_id == goal.id)
            .order_by(GoalCheckIn.recorded_on.desc(), GoalCheckIn.created_at.desc()).limit(RECENT).all())
    return {
        "cadence": goal.check_in_cadence,
        "total": round(amount, 2),
        "count": count,
        "last_on": rows[0].recorded_on.isoformat() if rows else None,
        "due": is_due(db, goal),
        "recent": [{"id": str(r.id), "amount": r.amount, "recorded_on": r.recorded_on.isoformat(), "note": r.note}
                   for r in rows],
    }


def record(db, goal: Goal, *, amount: Any, recorded_on: Any = None, note: str | None = None) -> GoalCheckIn:
    """Record an amount earned (positive) or lost (negative) since the last check-in. The caller refreshes the goal's
    measure and commits."""
    if goal.measure != "anchor":
        raise ValueError("only a goal measured by a number takes check-ins")
    if goal.status != "active":
        raise ValueError(f"this goal is {goal.status}; reopen it to check in")
    try:
        value = float(amount)
    except (TypeError, ValueError):
        raise ValueError("amount must be a number (negative for a loss)") from None
    if value != value or value in (float("inf"), float("-inf")):
        raise ValueError("amount must be a number (negative for a loss)")
    if recorded_on in (None, ""):
        day = _today()
    else:
        try:
            day = recorded_on if isinstance(recorded_on, date) else date.fromisoformat(str(recorded_on)[:10])
        except ValueError:
            raise ValueError("recorded_on must be a date, YYYY-MM-DD") from None
    if day > _today():
        raise ValueError("recorded_on cannot be in the future")
    row = GoalCheckIn(goal_id=goal.id, user_id=goal.user_id, amount=value, recorded_on=day,
                      note=(str(note).strip() or None) if note is not None else None)
    db.add(row)
    db.flush()
    return row


# ── The reminder (§11.2): email, once per due period ───────────────────────────────────────────────────────────


def _recipient(db, user_id) -> str | None:
    from AINDY.db.models.user import User

    user = db.query(User).filter(User.id == user_id).first()
    return getattr(user, "email", None)


def reminder_message(goal: Goal, amount: float, count: int, last_on: str | None,
                     runway: str | None = None) -> tuple[str, str]:
    unit = (goal.unit or "").strip()
    cadence = goal.check_in_cadence
    subject = f"{goal.name}: your {cadence} check-in"
    so_far = f"{amount:,.2f} {unit}".strip()
    target = f" of {goal.target_value:,.0f} {unit}".rstrip() if goal.target_value else ""
    since = f"since your last check-in ({last_on})" if last_on else "so far"
    body = (f"How much did you earn or lose {since}? Record it in A.I.N.D.Y.'s Goals panel, on the MasterPlan page "
            f"(a loss is a negative amount).\n\n"
            + (f"Recorded so far: {so_far}{target}, across {count} check-in{'s' if count != 1 else ''}.\n"
               if count else "Nothing recorded yet: until the first check-in the goal reads \"no check-in yet\".\n")
            + (f"\n{runway}\n" if runway else "")
            + f"\nThis reminder comes once a {'week' if cadence == 'weekly' else 'month'} while a check-in is due.")
    return subject, body


def _runway_line(db, goal: Goal, today: date) -> str | None:
    """CAPACITY_AND_RUNWAY_SPEC §6.1: a money goal's reminder asks for runway when the reading is missing or older than
    the check-in period. A failure here never stops the reminder."""
    try:
        from apps.masterplan.services.capacity import check_in_prompt, is_currency

        if not is_currency(goal.unit):
            return None
        return check_in_prompt(db, goal.user_id, goal.check_in_cadence, today)
    except Exception as exc:  # the reminder still goes without the line
        logger.warning("[goals] runway line for goal %s skipped: %s", goal.id, exc)
        return None


def remind_due(db, send=None, today: date | None = None) -> list[dict[str, Any]]:
    """Email each person whose goal's check-in is due, once per period. The period is recorded whether or not the send
    succeeded, so a failed send is not retried on every run (the release handoff's rule)."""
    today = today or _today()
    goals = (db.query(Goal).filter(Goal.status == "active", Goal.check_in_cadence.in_(CADENCES)).all())
    sent = []
    for goal in goals:
        key = period_key(goal.check_in_cadence, today)
        if goal.check_in_reminded_for == key or not is_due(db, goal, today):
            continue
        if send is None:
            from AINDY.platform_layer.email_channel import send_email as send
        amount, count = total(db, goal)
        last = (db.query(func.max(GoalCheckIn.recorded_on)).filter(GoalCheckIn.goal_id == goal.id).scalar())
        subject, body = reminder_message(goal, amount, count, last.isoformat() if last else None,
                                         runway=_runway_line(db, goal, today))
        to = _recipient(db, goal.user_id)
        result = (send(to=to, subject=subject, body=body, db=db, user_id=str(goal.user_id)) if to
                  else {"success": False, "error": "no recipient: the user has no email"})
        goal.check_in_reminded_for = key
        if not result.get("success"):
            logger.warning("[goals] check-in reminder for goal %s not delivered: %s", goal.id, result.get("error"))
        sent.append({"goal_id": str(goal.id), "period": key, "success": bool(result.get("success"))})
    db.commit()
    return sent


@outward_job
def scheduled_check_in_reminders() -> dict[str, Any]:
    """Daily. Outward: it mails, so the laptop's dev stack skips it."""
    from AINDY.db.database import SessionLocal

    db = SessionLocal()
    try:
        return {"reminders": remind_due(db)}
    except Exception as exc:
        logger.warning("[goals] check-in reminders failed: %s", exc)
        db.rollback()
        return {"reminders": [], "error": str(exc)}
    finally:
        db.close()
