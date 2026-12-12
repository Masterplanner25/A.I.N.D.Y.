"""
Infinity Algorithm Service — execution scoring engine.

Calculates five KPI scores from live data sources and rolls them
into a master score (0-100).

Score sources:
┌─────────────────────────┬────────────────────────────────────┐
│ KPI                     │ Data Sources                       │
├─────────────────────────┼────────────────────────────────────┤
│ execution_speed         │ task velocity, 14-day rolling avg  │
├─────────────────────────┼────────────────────────────────────┤
│ decision_efficiency     │ task completion rate,              │
│                         │ ARM analysis quality trend         │
├─────────────────────────┼────────────────────────────────────┤
│ ai_productivity_boost   │ ARM usage frequency,               │
│                         │ code quality improvement trend,    │
│                         │ directing minutes (capped per day) │
├─────────────────────────┼────────────────────────────────────┤
│ focus_quality           │ watcher session data,              │
│                         │ distraction ratio                  │
├─────────────────────────┼────────────────────────────────────┤
│ masterplan_progress     │ % tasks complete,                  │
│                         │ days ahead/behind target           │
└─────────────────────────┴────────────────────────────────────┘

Master score = weighted KPI average:
  execution_speed       × 0.25
  decision_efficiency   × 0.25
  ai_productivity_boost × 0.20
  focus_quality         × 0.15
  masterplan_progress   × 0.15

Called by:
- Task completion hook
- Watcher session_ended signal
- ARM analysis completion
- APScheduler daily recalculation (7am)
- Manual recalculation via API

All calculations are wrapped in try/except —
score failure never crashes parent workflows.
"""
import json
import logging
import math
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session
from AINDY.core.system_event_types import SystemEventTypes
from AINDY.platform_layer.registry import emit_event, get_symbol
from AINDY.platform_layer.user_ids import parse_user_id
from ..orchestration.concurrency import supports_managed_transactions, transaction_scope

logger = logging.getLogger(__name__)
_SCORE_WRITE_RETRY_LIMIT = 5


class _ConcurrentScoreWrite(RuntimeError):
    """Raised when a version-checked score write loses a concurrent update race."""

_ORCHESTRATOR_ACTIVE: ContextVar[bool] = ContextVar(
    "infinity_orchestrator_active",
    default=False,
)


def _db_user_id(user_id: str):
    parsed = parse_user_id(user_id)
    return parsed if parsed is not None else user_id


def _dispatch_task_syscall(user_id: str, db: Session) -> dict:
    from AINDY.kernel.syscall_dispatcher import SyscallContext, get_dispatcher

    ctx = SyscallContext(
        execution_unit_id=str(uuid.uuid4()),
        user_id=str(user_id),
        capabilities=["task.read"],
        trace_id="",
        metadata={"_db": db},
    )
    result = get_dispatcher().dispatch(
        "sys.v1.task.get_user_tasks",
        {"user_id": str(user_id)},
        ctx,
    )
    # Not `== "error"`: runtime 2.9.0 widened the syscall envelope to
    # success | partial | unknown | error. Anything that is not "success" must not
    # reach the success path — a `partial` read as success would score against a
    # half-fetched task list and report it as complete.
    if result["status"] != "success":
        logger.warning(
            "task syscall not successful for %s (status=%s): %s",
            user_id,
            result.get("status"),
            result.get("error"),
        )
        return {"tasks": []}
    return result["data"]


def _parse_task_end_time(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=timezone.utc)
    return parsed


def _get_user_tasks_for_scoring(user_id: str, db: Session) -> list[dict]:
    return _dispatch_task_syscall(user_id, db).get("tasks", [])


def _not_yet_due(task: dict, now: datetime | None = None) -> bool:
    """A pending task whose due date is still in the future — planned work, not a miss.

    Owner's call, 2026-09-26 (option B): decision_efficiency and masterplan_progress are both
    completed ÷ all tasks, so every task planned counted as a miss the moment it was created. That
    day's agent planning took the master score 54.9 → 39.1 while nothing was late (11 of 15
    pending tasks were not yet due). Such a task stays out of both ratios until its date arrives.
    A task with no due date, or one already started (`in_progress`), still counts: open-ended work
    is owed now.
    """
    if task.get("status") != "pending":
        return False
    due = _parse_task_end_time(task.get("due_date"))
    return due is not None and due > (now or datetime.now(timezone.utc))


@contextmanager
def orchestrator_score_context():
    token = _ORCHESTRATOR_ACTIVE.set(True)
    try:
        yield
    finally:
        _ORCHESTRATOR_ACTIVE.reset(token)


def _ensure_orchestrated() -> None:
    if not _ORCHESTRATOR_ACTIVE.get():
        raise RuntimeError(
            "Infinity score updates must be executed via apps.analytics.services.orchestration.infinity_orchestrator.execute()"
        )

# ── KPI Weights ──────────────────────────────────────────────────────────────

# ── Scoring window ───────────────────────────────────────────────────────────
SCORING_WINDOW_DAYS = 14

# ── Directing time in ai_productivity_boost (DIRECTING_TIME_SPEC decision 5, owner 2026-12-11) ──
# A day's directing minutes count up to this cap: the 20-minute join counts short breaks, so a long day overstates
# (12-06 read 869.8 minutes in one session). At the cap every day of the window, the component is 100.
DIRECTING_DAILY_CAP_MINUTES = 240.0


# ── Score normalization helpers ──────────────────────────────────────────────

def _normalize(value: float, min_val: float, max_val: float) -> float:
    """Normalize a value to 0-100 range, clamped."""
    if max_val <= min_val:
        return 50.0
    normalized = (value - min_val) / (max_val - min_val)
    return round(max(0.0, min(100.0, normalized * 100)), 2)


def _sigmoid_score(value: float, midpoint: float, steepness: float = 1.0) -> float:
    """
    Sigmoid-based scoring. Returns 0-100.
    At midpoint → ~50. Above midpoint → > 50. Below → < 50.
    Steepness controls how quickly score rises.
    """
    try:
        sig = 1 / (1 + math.exp(-steepness * (value - midpoint)))
        return round(sig * 100, 2)
    except (OverflowError, ZeroDivisionError):
        return 50.0


# ── KPI Calculators ──────────────────────────────────────────────────────────

def calculate_execution_speed(user_id: str, db: Session) -> tuple:
    """Execution Speed Score (0-100) — see `_execution_speed_with_sample`.

    Returns (score: float, data_points_used: int)
    """
    score, recent, _completed = _execution_speed_with_sample(user_id, db)
    return score, recent


def _execution_speed_with_sample(user_id: str, db: Session) -> tuple:
    """
    Execution Speed Score (0-100), plus the lifetime completion count it was computed from.

    Measures: task completion velocity vs the user's own historical baseline.

    Formula:
      current_velocity = tasks completed in 14 days / 14
      historical_avg = all completed tasks / days since first task
      score = sigmoid(current / historical ratio, midpoint=1.0, steepness=3.0)

      ratio > 1.0 = faster than usual → score > 50
      ratio < 1.0 = slower than usual → score < 50
      ratio = 1.0 = exactly on average → score = 50

    Returns (score: float, data_points_used: int, lifetime_completions: int). The third value
    gates this KPI's weight in the master (`EXECUTION_SPEED_FULL_WEIGHT_AT`, §9.4 option C).
    """
    try:
        now = datetime.now(timezone.utc)
        window_start = now - timedelta(days=SCORING_WINDOW_DAYS)
        tasks = _get_user_tasks_for_scoring(user_id, db)

        completed_tasks = [
            task for task in tasks
            if task.get("status") == "completed"
        ]

        recent = 0
        for task in completed_tasks:
            end_time = _parse_task_end_time(task.get("end_time"))
            if end_time is not None and end_time >= window_start:
                recent += 1

        current_velocity = recent / SCORING_WINDOW_DAYS

        completed_end_times = sorted(
            end_time
            for end_time in (
                _parse_task_end_time(task.get("end_time"))
                for task in completed_tasks
            )
            if end_time is not None
        )
        if not completed_end_times:
            return 50.0, recent, len(completed_tasks)

        first_end = completed_end_times[0]
        if first_end.tzinfo is None:
            first_end = first_end.replace(tzinfo=timezone.utc)
        days_active = max(1, (now - first_end).days)

        total_completed = len(completed_tasks)

        historical_avg = total_completed / days_active

        if historical_avg == 0:
            ratio = 1.0 if current_velocity == 0 else 2.0
        else:
            ratio = current_velocity / historical_avg

        score = _sigmoid_score(ratio, 1.0, steepness=3.0)
        return score, recent, total_completed

    except Exception as e:
        logger.warning("execution_speed calc failed: %s", e)
        return 50.0, 0, 0


def calculate_decision_efficiency(user_id: str, db: Session) -> tuple:
    """
    Decision Efficiency Score (0-100).

    Measures: task completion rate + ARM analysis quality trend.

    Formula:
      completion_rate = completed / (completed + pending + in_progress)
        — a pending task not yet due is left out (`_not_yet_due`, owner 2026-09-26)
      arm_avg = average (architecture_score + integrity_score) / 2 in last 14 days
      arm_quality = arm_avg / 10  (0-1 scale)
      score = (completion_rate × 60) + (arm_quality × 40)

    Returns (score: float, data_points_used: int)
    """
    try:
        from apps.arm.public import get_analysis_quality_signals

        tasks = _get_user_tasks_for_scoring(user_id, db)
        now = datetime.now(timezone.utc)

        completed = sum(1 for task in tasks if task.get("status") == "completed")
        pending = sum(
            1 for task in tasks
            if task.get("status") in {"pending", "in_progress"} and not _not_yet_due(task, now)
        )

        total = completed + pending
        completion_rate = completed / total if total > 0 else 0.5

        # ARM quality — computed by the ARM domain (single source of truth), not
        # re-parsed from ARM's result_full schema here.
        signals = get_analysis_quality_signals(user_id, db, window_days=SCORING_WINDOW_DAYS)
        arm_quality = signals["quality_avg"] / 10.0
        score = round((completion_rate * 60) + (arm_quality * 40), 2)
        return min(100.0, score), signals["usage_count"] + total

    except Exception as e:
        logger.warning("decision_efficiency calc failed: %s", e)
        return 50.0, 0


def _directing_component(user_id: str, db: Session) -> tuple:
    """Directing time's part of `ai_productivity_boost` (0-100), or None when the user has none in the window.

    Read through `sys.v1.directing.daily_minutes` (automation owns directing events; analytics imports nothing from it).
    Each day counts up to DIRECTING_DAILY_CAP_MINUTES; the component is the window's mean capped day over the cap.

    Returns (component: float | None, days_with_directing: int)
    """
    try:
        from AINDY.kernel.syscall_dispatcher import get_dispatcher, make_syscall_ctx_from_tool

        syscall_ctx = make_syscall_ctx_from_tool(str(user_id), capabilities=["directing.read"])
        syscall_ctx.metadata["_db"] = db
        result = get_dispatcher().dispatch(
            "sys.v1.directing.daily_minutes", {"window_days": SCORING_WINDOW_DAYS}, syscall_ctx,
        )
        if result.get("status") != "success":
            return None, 0
        days = [float(day.get("minutes") or 0) for day in (result.get("data") or {}).get("days") or []]
        days = [minutes for minutes in days if minutes > 0]
        if not days:
            return None, 0
        capped = sum(min(minutes, DIRECTING_DAILY_CAP_MINUTES) for minutes in days)
        component = capped / SCORING_WINDOW_DAYS / DIRECTING_DAILY_CAP_MINUTES * 100
        return round(min(100.0, component), 2), len(days)
    except Exception as e:
        logger.warning("directing component failed: %s", e)
        return None, 0


def calculate_ai_productivity_boost(user_id: str, db: Session) -> tuple:
    """
    AI Productivity Boost Score (0-100).

    Measures: ARM usage frequency + code quality improvement trend, and the time the
    person spends directing agents (DIRECTING_TIME_SPEC decision 5, 2026-12-11).

    Formula:
      usage_freq = ARM analyses in 14 days
      quality_trend = latest ARM avg score - earliest ARM avg score (in window)
      arm = sigmoid(usage_freq, midpoint=5) × 0.5 +
            normalized_trend(-5..+5 → 0..100) × 0.5
      directing = mean over 14 days of min(day's directing minutes, 240) / 240 × 100
      score = arm × 0.5 + directing × 0.5, or arm alone when there is no directing time

    Returns (score: float, data_points_used: int)
    """
    try:
        from apps.arm.public import get_analysis_quality_signals

        # ARM usage + code-quality trend — computed by the ARM domain (single source
        # of truth), not re-parsed from ARM's result_full schema here.
        signals = get_analysis_quality_signals(user_id, db, window_days=SCORING_WINDOW_DAYS)
        usage_count = signals["usage_count"]
        usage_score = _sigmoid_score(usage_count, 5.0, steepness=0.5)
        # quality_trend is 0.0 for < 2 analyses, so _normalize -> 50.0 (the prior default).
        trend_score = _normalize(signals["quality_trend"], -5.0, 5.0)

        score = round((usage_score * 0.5) + (trend_score * 0.5), 2)
        directing, directing_days = _directing_component(user_id, db)
        if directing is not None:
            score = round((score * 0.5) + (directing * 0.5), 2)
        return min(100.0, score), usage_count + directing_days

    except Exception as e:
        logger.warning("ai_productivity_boost calc failed: %s", e)
        return 50.0, 0


def calculate_focus_quality(user_id: str, db: Session) -> tuple:
    """
    Focus Quality Score (0-100).

    Measures: watcher session data — duration, distractions, focus achievement.

    Filters by user_id when available; falls back to neutral (50.0) when the
    user has no associated watcher signals.

    Formula:
      avg_duration_score = sigmoid(avg_session_minutes, midpoint=30, steepness=0.1)
      distraction_score = 100 - (avg_distractions_per_session × 10)
      achievement_rate = focus_achieved_signals / session_ended_signals

      score = (avg_duration_score × 0.4) +
              (distraction_score × 0.4) +
              (achievement_rate × 100 × 0.2)

    Returns (score: float, data_points_used: int)
    """
    try:
        from AINDY.kernel.syscall_dispatcher import get_dispatcher, make_syscall_ctx_from_tool

        now = datetime.now(timezone.utc)
        window_start = now - timedelta(days=SCORING_WINDOW_DAYS)
        syscall_ctx = make_syscall_ctx_from_tool(str(user_id), capabilities=["watcher.query"])
        syscall_ctx.metadata["_db"] = db

        def _list_watcher_signals(*, user_id, signal_type: str, limit: int) -> list[dict]:
            result = get_dispatcher().dispatch(
                "sys.v1.watcher.query",
                {
                    "user_id": str(user_id),
                    "signal_type": signal_type,
                    "limit": limit,
                },
                syscall_ctx,
            )
            if result.get("status") != "success":
                return []
            return list((result.get("data") or {}).get("signals") or [])

        sessions = [
            signal
            for signal in _list_watcher_signals(user_id=user_id, signal_type="session_ended", limit=500)
            if _parse_task_end_time(signal.get("received_at")) is None
            or _parse_task_end_time(signal.get("received_at")) >= window_start
        ]

        if not sessions:
            return 50.0, 0

        # Average session duration
        durations = [float(signal.get("duration_seconds") or 0) for signal in sessions]
        avg_duration_minutes = sum(durations) / len(durations) / 60
        duration_score = _sigmoid_score(avg_duration_minutes, 30.0, steepness=0.1)

        # Average distractions: count distraction_detected signals per session
        distraction_signals = len(
            [
                signal
                for signal in _list_watcher_signals(user_id=user_id, signal_type="distraction_detected", limit=1000)
                if _parse_task_end_time(signal.get("received_at")) is None
                or _parse_task_end_time(signal.get("received_at")) >= window_start
            ]
        )

        avg_distractions = distraction_signals / len(sessions)
        distraction_score = max(0.0, 100.0 - (avg_distractions * 10))

        # Focus achievement rate
        focus_achieved = len(
            [
                signal
                for signal in _list_watcher_signals(user_id=user_id, signal_type="focus_achieved", limit=1000)
                if _parse_task_end_time(signal.get("received_at")) is None
                or _parse_task_end_time(signal.get("received_at")) >= window_start
            ]
        )

        achievement_rate = focus_achieved / len(sessions)

        score = round(
            (duration_score * 0.4) +
            (distraction_score * 0.4) +
            (achievement_rate * 100 * 0.2),
            2
        )
        return min(100.0, score), len(sessions)

    except Exception as e:
        logger.warning("focus_quality calc failed: %s", e)
        return 50.0, 0


# The components of the last `calculate_masterplan_progress` call per user, so the attainment
# shadow (recorded at score-persist time, after the KPI is computed) can blend without
# recomputing the plan read. Process-local and best-effort; a missing entry means no row.
_LAST_PROGRESS_COMPONENTS: dict = {}


def calculate_masterplan_progress(user_id: str, db: Session) -> tuple:
    """
    MasterPlan Progress Score (0-100).

    Measures: % of tasks complete + days ahead/behind target.

    Formula:
      completion_pct = completed_tasks / total_tasks
        — a pending task not yet due is left out (`_not_yet_due`, owner 2026-09-26)
      schedule_score = sigmoid(days_ahead_behind, midpoint=0, steepness=0.05)
        positive (ahead) → score > 50
        negative (behind) → score < 50

      score = (completion_pct × 100 × 0.6) + (schedule_score × 0.4)

    Returns 50.0 if no active MasterPlan.
    Returns (score: float, data_points_used: int)
    """
    try:
        MasterPlan = get_symbol("MasterPlan")
        if MasterPlan is None:
            return 50.0, 0

        plan = db.query(MasterPlan).filter(
            MasterPlan.user_id == user_id,
            MasterPlan.is_active.is_(True),
        ).first()

        if not plan:
            return 50.0, 0

        now = datetime.now(timezone.utc)
        tasks = [
            task for task in _get_user_tasks_for_scoring(user_id, db)
            if not _not_yet_due(task, now)
        ]
        total = len(tasks)
        completed = sum(1 for task in tasks if task.get("status") == "completed")

        completion_pct = completed / total if total > 0 else 0.0

        schedule_score = 50.0
        if plan.days_ahead_behind is not None:
            schedule_score = _sigmoid_score(
                float(plan.days_ahead_behind),
                0.0,
                steepness=0.05,
            )

        score = round((completion_pct * 100 * 0.6) + (schedule_score * 0.4), 2)
        live = min(100.0, score)

        # ★ Attainment (MASTERPLAN_GOAL_ATTAINMENT_SPEC §6). Phase 2 is the SHADOW: the §5
        # blend is recorded next to `live` and changes nothing. Phase 3 is the flip, behind
        # AINDY_MASTERPLAN_GOAL_ATTAINMENT, default off. Both paths are non-fatal: a broken
        # attainment read leaves the live number exactly as it was.
        from apps.analytics.services.integration import goal_attainment as ga

        _LAST_PROGRESS_COMPONENTS[str(user_id)] = {
            "masterplan_id": plan.id,
            "completion_pct": completion_pct,
            "schedule_score": schedule_score,
            "live_score": live,
        }
        if ga.live_enabled():
            try:
                att = ga.resolve_objective_attainment(db, user_id=str(user_id), masterplan_id=plan.id)
                pct = (att.get("plan") or {}).get("attainment_pct") if att.get("supported") else None
                return ga.blend_with_attainment(
                    completion_pct=completion_pct, schedule_score=schedule_score, attainment_pct=pct,
                ), total
            except Exception as exc:  # pragma: no cover - defensive
                logger.warning("[GoalAttainment] live blend failed, using live formula: %s", exc)
        return live, total

    except Exception as e:
        logger.warning("masterplan_progress calc failed: %s", e)
        return 50.0, 0


# ── KPI Snapshot ─────────────────────────────────────────────────────────────

def get_user_kpi_snapshot(user_id: str, db: Session) -> Optional[dict]:
    """
    Return the latest KPI snapshot for a user from user_scores.

    Returns a dict with master_score + individual KPI scores, or None
    if the user has no computed scores yet.

    Used by the agent planner to inject live context into the system prompt.
    Never raises.
    """
    try:
        user_db_id = _db_user_id(user_id)
        from apps.analytics.models import UserScore

        score = db.query(UserScore).filter(
            UserScore.user_id == user_db_id
        ).first()

        if not score:
            return None

        return {
            "master_score": score.master_score,
            "execution_speed": score.execution_speed_score,
            "decision_efficiency": score.decision_efficiency_score,
            "ai_productivity_boost": score.ai_productivity_boost_score,
            "focus_quality": score.focus_quality_score,
            "masterplan_progress": score.masterplan_progress_score,
            "confidence": score.confidence,
        }
    except Exception as exc:
        logger.warning("get_user_kpi_snapshot failed for %s: %s", user_id, exc)
        return None


# ── Master Calculator ────────────────────────────────────────────────────────

def calculate_infinity_score(
    user_id: str,
    db: Session,
    trigger_event: str = "manual",
) -> Optional[dict]:
    """
    Calculate and persist the full Infinity score.

    Computes all 5 KPIs, rolls them into a master score, persists to
    user_scores (upsert) and score_history (append), and returns the result.

    Never raises — returns None on failure.

    trigger_event: "task_completion" | "session_ended" |
                   "arm_analysis" | "scheduled" | "manual"
    """
    try:
        _ensure_orchestrated()
        from apps.analytics.models import UserScore, ScoreHistory
        from .kpi_weight_service import (
            EXECUTION_SPEED_FULL_WEIGHT_AT,
            get_effective_weights,
            sample_gated_weights,
        )
        from .three_axis_composition import advisory_enabled, compute_advisory_breakdown
        user_db_id = _db_user_id(user_id)
        for attempt in range(_SCORE_WRITE_RETRY_LIMIT):
            try:
                with transaction_scope(db):
                    now = datetime.now(timezone.utc)
                    if supports_managed_transactions(db):
                        existing = db.execute(
                            select(UserScore)
                            .where(UserScore.user_id == user_db_id)
                            .with_for_update()
                        ).scalar_one_or_none()
                    else:
                        existing = (
                            db.query(UserScore)
                            .filter(UserScore.user_id == user_db_id)
                            .first()
                        )

                    if existing is None:
                        existing = UserScore(
                            user_id=user_db_id,
                            master_score=0.0,
                            execution_speed_score=0.0,
                            decision_efficiency_score=0.0,
                            ai_productivity_boost_score=0.0,
                            focus_quality_score=0.0,
                            masterplan_progress_score=0.0,
                            confidence="baseline",
                            data_points_used=0,
                            trigger_event="baseline",
                            calculated_at=now,
                            updated_at=now,
                            lock_version=1,
                        )
                        db.add(existing)
                        db.flush()

                    previous_master = float(existing.master_score or 0.0)
                    previous_version = int(existing.lock_version or 0)

                    exec_speed, dp1, speed_samples = _execution_speed_with_sample(user_id, db)
                    decision_eff, dp2 = calculate_decision_efficiency(user_id, db)
                    ai_boost, dp3 = calculate_ai_productivity_boost(user_id, db)
                    focus_qual, dp4 = calculate_focus_quality(user_id, db)
                    plan_progress, dp5 = calculate_masterplan_progress(user_id, db)
                    total_data_points = dp1 + dp2 + dp3 + dp4 + dp5
                    # §9.4 option C: execution_speed weighs in proportion to how many completions
                    # it rests on, up to EXECUTION_SPEED_FULL_WEIGHT_AT. Applied here only; the
                    # learned per-user weights are never rewritten by it.
                    effective_weights = sample_gated_weights(
                        get_effective_weights(db, user_id),
                        kpi="execution_speed",
                        samples=speed_samples,
                        full_at=EXECUTION_SPEED_FULL_WEIGHT_AT,
                    )

                    master = round(
                        exec_speed * effective_weights["execution_speed"] +
                        decision_eff * effective_weights["decision_efficiency"] +
                        ai_boost * effective_weights["ai_productivity_boost"] +
                        focus_qual * effective_weights["focus_quality"] +
                        plan_progress * effective_weights["masterplan_progress"],
                        2,
                    )
                    behavioral_master = master

                    # Phase C: three-axis advisory. When AINDY_INFINITY_THREE_AXIS_ADVISORY is
                    # on, the persisted master becomes the bounded Worth+Trajectory blend of the
                    # behavioral anchor (≥80%). Off (default) → byte-identical to behavioral.
                    # Missing axes return their weight to the anchor, so it never drags a score.
                    # Non-fatal: any error falls back to the behavioral master; scoring is never
                    # broken by the blend. The behavioral KPI columns below stay behavioral —
                    # only master_score reflects the advisory blend.
                    advisory_breakdown = None
                    if advisory_enabled():
                        try:
                            advisory_breakdown = compute_advisory_breakdown(
                                db, user_id,
                                behavioral_master=behavioral_master,
                                behavioral_kpis={
                                    "execution_speed": exec_speed,
                                    "decision_efficiency": decision_eff,
                                    "ai_productivity_boost": ai_boost,
                                    "focus_quality": focus_qual,
                                    "masterplan_progress": plan_progress,
                                },
                                effective_weights=effective_weights,
                            )
                            master = advisory_breakdown["advisory_master"]
                        except Exception as _adv_exc:  # pragma: no cover - defensive
                            logger.warning("[three_axis] advisory blend skipped (non-fatal): %s", _adv_exc)
                            advisory_breakdown = None

                    if total_data_points >= 50:
                        confidence = "high"
                    elif total_data_points >= 10:
                        confidence = "medium"
                    else:
                        confidence = "low"

                    score_delta = master - previous_master
                    next_version = previous_version + 1

                    if supports_managed_transactions(db):
                        updated = (
                            db.query(UserScore)
                            .filter(
                                UserScore.id == existing.id,
                                UserScore.lock_version == previous_version,
                            )
                            .update(
                                {
                                    UserScore.master_score: master,
                                    UserScore.execution_speed_score: exec_speed,
                                    UserScore.decision_efficiency_score: decision_eff,
                                    UserScore.ai_productivity_boost_score: ai_boost,
                                    UserScore.focus_quality_score: focus_qual,
                                    UserScore.masterplan_progress_score: plan_progress,
                                    UserScore.data_points_used: total_data_points,
                                    UserScore.confidence: confidence,
                                    UserScore.trigger_event: trigger_event,
                                    UserScore.calculated_at: now,
                                    UserScore.updated_at: now,
                                    UserScore.lock_version: next_version,
                                },
                                synchronize_session=False,
                            )
                        )
                        if updated != 1:
                            raise _ConcurrentScoreWrite(f"Lost score update race for user {user_id}")
                    else:
                        existing.master_score = master
                        existing.execution_speed_score = exec_speed
                        existing.decision_efficiency_score = decision_eff
                        existing.ai_productivity_boost_score = ai_boost
                        existing.focus_quality_score = focus_qual
                        existing.masterplan_progress_score = plan_progress
                        existing.data_points_used = total_data_points
                        existing.confidence = confidence
                        existing.trigger_event = trigger_event
                        existing.calculated_at = now
                        existing.updated_at = now
                        existing.lock_version = next_version
                        db.add(existing)

                    history_entry = ScoreHistory(
                        user_id=user_db_id,
                        master_score=master,
                        execution_speed_score=exec_speed,
                        decision_efficiency_score=decision_eff,
                        ai_productivity_boost_score=ai_boost,
                        focus_quality_score=focus_qual,
                        masterplan_progress_score=plan_progress,
                        trigger_event=trigger_event,
                        score_delta=round(score_delta, 2),
                        calculated_at=now,
                    )
                    db.add(history_entry)
                    db.flush()
                break
            except _ConcurrentScoreWrite:
                db.rollback()
                if attempt == _SCORE_WRITE_RETRY_LIMIT - 1:
                    raise
                continue

        logger.info(
            "Infinity score for %s: %.1f (delta %+.1f, trigger=%s)",
            user_id, master, score_delta, trigger_event
        )
        # Phase B: three-axis shadow — record Volume/Worth/Trajectory next to master_score
        # when AINDY_INFINITY_THREE_AXIS_SHADOW is on. No-op otherwise; non-fatal (scoring
        # must never break). Drives nothing — observability for the soak.
        try:
            from apps.analytics.services.scoring.three_axis_service import shadow_log_three_axes

            shadow_log_three_axes(db, user_id=user_id, master_score=master, trigger_event=trigger_event)
        except Exception as _shadow_exc:  # pragma: no cover - defensive
            logger.debug("[three_axis] shadow hook skipped: %s", _shadow_exc)
        # Attainment shadow (MASTERPLAN_GOAL_ATTAINMENT_SPEC §6 Phase 2): what plan_progress
        # would have been with attribution-based attainment blended in, recorded next to what
        # it was. Drives nothing. Same non-fatal contract as the three-axis hook.
        try:
            from apps.analytics.services.integration import goal_attainment as _ga

            _components = _LAST_PROGRESS_COMPONENTS.pop(str(user_id), None)
            if _components is not None:
                _ga.shadow_log_attainment(
                    db, user_id=user_id, trigger_event=trigger_event, **_components,
                )
        except Exception as _att_exc:  # pragma: no cover - defensive
            logger.debug("[GoalAttainment] shadow hook skipped: %s", _att_exc)
        emit_event(
            SystemEventTypes.ANALYTICS_SCORE_UPDATED,
            {
                "user_id": str(user_id),
                "score": float(master),
                "kpi_breakdown": {
                    "execution_speed": float(exec_speed),
                    "decision_efficiency": float(decision_eff),
                    "ai_productivity_boost": float(ai_boost),
                    "focus_quality": float(focus_qual),
                    "masterplan_progress": float(plan_progress),
                },
                "computed_at": now.isoformat(),
            },
        )

        return {
            "user_id": user_id,
            "master_score": master,
            "kpis": {
                "execution_speed": exec_speed,
                "decision_efficiency": decision_eff,
                "ai_productivity_boost": ai_boost,
                "focus_quality": focus_qual,
                "masterplan_progress": plan_progress,
            },
            "weights": effective_weights,
            # Phase C: present when the advisory flag is on — the blend that produced
            # master_score (behavioral anchor + Worth + Trajectory). None when off.
            "three_axis_advisory": advisory_breakdown,
            "metadata": {
                "confidence": confidence,
                "data_points_used": total_data_points,
                "trigger_event": trigger_event,
                "score_delta": round(score_delta, 2),
                "lock_version": int(existing.lock_version or 0),
                "calculated_at": now.isoformat(),
            },
        }

    except _ConcurrentScoreWrite as e:
        reason = "concurrent_write"
        logger.error(
            "Infinity score write failed for user %s after %d attempts: %s",
            user_id,
            _SCORE_WRITE_RETRY_LIMIT,
            e,
        )
        try:
            from AINDY.platform_layer.metrics import infinity_score_write_failures_total

            infinity_score_write_failures_total.labels(reason=reason).inc()
        except Exception:
            pass
        try:
            from AINDY.core.system_event_service import emit_error_event
            from AINDY.db.database import SessionLocal

            _err_db = SessionLocal()
            try:
                emit_error_event(
                    db=_err_db,
                    error_type="infinity_score.concurrent_write_failure",
                    message=f"Score write failed after {_SCORE_WRITE_RETRY_LIMIT} retries",
                    user_id=_db_user_id(user_id) if user_id else None,
                    payload={
                        "retry_limit": _SCORE_WRITE_RETRY_LIMIT,
                        "trigger_event": trigger_event,
                    },
                    required=False,
                )
                _err_db.commit()
            finally:
                _err_db.close()
        except Exception:
            pass
        return None
    except Exception as e:
        logger.warning("Infinity score calculation failed for %s: %s", user_id, e)
        try:
            from AINDY.platform_layer.metrics import infinity_score_write_failures_total

            infinity_score_write_failures_total.labels(reason="unknown").inc()
        except Exception:
            pass
        return None


