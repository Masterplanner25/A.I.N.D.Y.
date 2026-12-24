"""Capacity and runway (CAPACITY_AND_RUNWAY_SPEC, phase 1; decisions taken by the owner 2026-12-23).

The person declares two numbers now and then: what is available to spend, and what goes out each month. Runway is
their ratio, derived on read and never stored, so it cannot age into a lie; the reading's `as_of` says how old the
claim is. A stale reading is flagged, never decayed (§10).

**Feasibility, never achievement** (§5.5): nothing that scores, ranks or measures a goal reads this module.
`tests/unit/test_capacity_runway.py` holds the list of the modules allowed to import it.
"""
from __future__ import annotations

import math
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from apps.masterplan.capacity import CapacityDeclaration

SCOPES = ("combined", "personal", "business")  # decision 2: one reading, scoped; a split is a second row
STALE_AFTER_DAYS = 31   # a monthly reading is due again after a month
TREND_READINGS = 3      # §5.4: the last three runways, oldest first
RECENT = 6              # readings listed with the panel
MAX_AMOUNT = 1e12


def _today() -> date:
    return datetime.now(timezone.utc).date()


def _amount(value: Any, name: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} must be a number")
    if not math.isfinite(number) or number < 0 or number > MAX_AMOUNT:
        raise ValueError(f"{name} must be 0 or more")
    return number


def _scope(value: Any) -> str:
    scope = str(value or "combined").strip().lower()
    if scope not in SCOPES:
        raise ValueError(f"scope must be one of: {', '.join(SCOPES)}")
    return scope


def _currency(value: Any) -> str:
    currency = str(value or "USD").strip().upper()
    if len(currency) != 3 or not currency.isalpha():
        raise ValueError("currency must be a three-letter code, such as USD")
    return currency


def _as_of(value: Any, today: date) -> date:
    if value in (None, ""):
        return today
    day = value if isinstance(value, date) else date.fromisoformat(str(value)[:10])
    if day > today + timedelta(days=1):  # a day of slack for the person's own time zone
        raise ValueError("as_of cannot be in the future")
    return day


def runway_months(liquid_balance: float, monthly_burn: float) -> float | None:
    """Months the balance lasts with no new income. None when nothing goes out (§5.4)."""
    if monthly_burn is None or monthly_burn <= 0:
        return None
    return round(float(liquid_balance) / float(monthly_burn), 1)


def _view(row: CapacityDeclaration, today: date) -> dict[str, Any]:
    staleness = (today - row.as_of).days
    return {
        "id": str(row.id),
        "liquid_balance": row.liquid_balance,
        "monthly_burn": row.monthly_burn,
        "currency": row.currency,
        "scope": row.scope,
        "as_of": row.as_of.isoformat(),
        "source": row.source,
        "note": row.note,
        "runway_months": runway_months(row.liquid_balance, row.monthly_burn),
        "staleness_days": staleness,
        "stale": staleness > STALE_AFTER_DAYS,
    }


def _readings(db, user_id) -> list[CapacityDeclaration]:
    return (db.query(CapacityDeclaration)
            .filter(CapacityDeclaration.user_id == uuid.UUID(str(user_id)))
            .order_by(CapacityDeclaration.as_of.desc(), CapacityDeclaration.created_at.desc())
            .all())


def overview(db, user_id, today: date | None = None) -> dict[str, Any]:
    """The latest reading per scope with its runway, age and trend, and the recent readings. Nothing manufactured:
    no reading means `current` is empty, never a runway of 0."""
    today = today or _today()
    rows = _readings(db, user_id)
    current: list[dict[str, Any]] = []
    for scope in SCOPES:
        mine = [r for r in rows if r.scope == scope]
        if not mine:
            continue
        view = _view(mine[0], today)
        view["trend"] = [runway_months(r.liquid_balance, r.monthly_burn) for r in reversed(mine[:TREND_READINGS])]
        current.append(view)
    return {
        "current": current,
        "recent": [_view(r, today) for r in rows[:RECENT]],
        "count": len(rows),
        "stale_after_days": STALE_AFTER_DAYS,
    }


def record(db, user_id, *, liquid_balance: Any, monthly_burn: Any, currency: Any = None, scope: Any = None,
           as_of: Any = None, note: str | None = None, today: date | None = None) -> dict[str, Any]:
    """Append a reading. Never edits an earlier one (§5.3)."""
    today = today or _today()
    row = CapacityDeclaration(
        user_id=uuid.UUID(str(user_id)),
        liquid_balance=_amount(liquid_balance, "liquid_balance"),
        monthly_burn=_amount(monthly_burn, "monthly_burn"),
        currency=_currency(currency),
        scope=_scope(scope),
        as_of=_as_of(as_of, today),
        source="declared",
        note=(str(note).strip()[:500] or None) if note else None,
    )
    db.add(row)
    db.commit()
    return overview(db, user_id, today)


def delete(db, user_id, reading_id: str, today: date | None = None) -> dict[str, Any]:
    """The person removes one of their readings (a mistake). Someone else's, or a missing one, is a LookupError."""
    try:
        rid = uuid.UUID(str(reading_id))
    except ValueError:
        raise LookupError(reading_id)
    row = (db.query(CapacityDeclaration)
           .filter(CapacityDeclaration.id == rid, CapacityDeclaration.user_id == uuid.UUID(str(user_id)))
           .first())
    if row is None:
        raise LookupError(reading_id)
    db.delete(row)
    db.commit()
    return overview(db, user_id, today)


# ── phase 2: runway as evidence on the pace and phase-advance proposals (§4) ───────────────────────────────────────

DAYS_PER_MONTH = 30.44


def _runs_out_on(view: dict[str, Any]) -> date | None:
    """The day a reading's balance runs out with no new income, counted from the day it was true."""
    months = view.get("runway_months")
    if months is None:
        return None
    return date.fromisoformat(view["as_of"]) + timedelta(days=round(months * DAYS_PER_MONTH))


def for_proposal(db, user_id, *, until: date | None, needs_months: int | None = None,
                 today: date | None = None) -> dict[str, Any]:
    """Runway beside a proposal: months, age, the day it runs out, and whether that is before `until` (the date the
    proposal would commit to). Months and dates only, never the balance or the outgoings. Evidence: it changes what a
    proposal says, never what confirming it does. `readings` is empty when nothing was declared."""
    today = today or _today()
    readings = []
    for view in overview(db, user_id, today)["current"]:
        out = _runs_out_on(view)
        readings.append({
            "scope": view["scope"],
            "runway_months": view["runway_months"],
            "as_of": view["as_of"],
            "staleness_days": view["staleness_days"],
            "stale": view["stale"],
            "runs_out_on": out.isoformat() if out else None,
            "short": bool(until and out and out < until),
        })
    return {
        "readings": readings,
        "until": until.isoformat() if until else None,
        "needs_months": needs_months,
        "short": any(r["short"] for r in readings),
        "stale": any(r["stale"] for r in readings),
    }


# ── phase 3: asked for at the money check-in (§6.1) ────────────────────────────────────────────────────────────────

PERIOD_DAYS = {"weekly": 7, "monthly": STALE_AFTER_DAYS}


def is_currency(unit: Any) -> bool:
    """A goal whose unit is a three-letter currency code (Financial Freedom: USD) is a money goal; only its check-in
    asks for runway."""
    text_ = str(unit or "").strip()
    return len(text_) == 3 and text_.isalpha() and text_.isupper()


def check_reading(liquid_balance: Any, monthly_burn: Any) -> bool:
    """Whether a check-in carries a runway reading: both numbers or neither. Refuses one without the other, or a
    refused value, before anything is written."""
    given = [v is not None and v != "" for v in (liquid_balance, monthly_burn)]
    if not any(given):
        return False
    if not all(given):
        raise ValueError("a runway reading needs both what is available and what goes out each month")
    _amount(liquid_balance, "liquid_balance")
    _amount(monthly_burn, "monthly_burn")
    return True


def check_in_prompt(db, user_id, cadence: str | None, today: date | None = None) -> str | None:
    """The sentence the check-in reminder adds when the person's latest runway reading is older than the check-in
    period, or there is none. None when a recent reading exists. Optional by wording: skipping it changes nothing."""
    today = today or _today()
    rows = _readings(db, user_id)
    period = PERIOD_DAYS.get(str(cadence or ""), STALE_AFTER_DAYS)
    tail = ("When you check in you can also add what you have available and what goes out each month, so the plan "
            "can tell you whether its next phase is affordable. It is optional.")
    if not rows:
        return f"You have no runway reading yet. {tail}"
    age = (today - rows[0].as_of).days
    if age <= period:
        return None
    return f"Your runway reading is from {age} days ago. {tail}"


# ── decision 5: the planner's runway line ──────────────────────────────────────────────────────────────────────────

def for_planner(db, user_id, today: date | None = None) -> list[dict[str, Any]]:
    """What the agent's planner sees: per scope, the runway in months and how old the reading is. Never the balance or
    the outgoings (decision 5). Empty when nothing was declared. Not exposed over MCP (decision 6): only the
    `masterplan.planning_context` job, which only the planner reads, calls this."""
    return [{"scope": v["scope"], "runway_months": v["runway_months"], "as_of": v["as_of"],
             "staleness_days": v["staleness_days"], "stale": v["stale"]}
            for v in overview(db, user_id, today)["current"]]
