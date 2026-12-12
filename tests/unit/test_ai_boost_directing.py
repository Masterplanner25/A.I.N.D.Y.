"""DIRECTING_TIME_SPEC decision 5 (owner, 2026-12-11): directing time feeds `ai_productivity_boost`, capped per day.

The component is read through `sys.v1.directing.daily_minutes`; here the dispatcher is replaced, so these test the
arithmetic and the fallbacks, not automation's read (that is `test_directing_read.py`).
"""
from __future__ import annotations

import pytest

import apps.analytics.services.scoring.infinity_service as infs

pytestmark = pytest.mark.app_profile

_NO_ARM = {"usage_count": 0, "quality_avg": 5.0, "quality_earliest": 5.0, "quality_latest": 5.0, "quality_trend": 0.0}
_ARM_ONLY = round(infs._sigmoid_score(0, 5.0, steepness=0.5) * 0.5 + 50.0 * 0.5, 2)  # 28.8: no ARM analyses


class _Dispatcher:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def dispatch(self, name, payload, ctx):
        self.calls.append((name, payload, list(ctx.capabilities)))
        return self.result


@pytest.fixture
def no_arm(monkeypatch):
    monkeypatch.setattr("apps.arm.public.get_analysis_quality_signals", lambda *a, **k: dict(_NO_ARM))


def _serve(monkeypatch, result):
    dispatcher = _Dispatcher(result)
    monkeypatch.setattr("AINDY.kernel.syscall_dispatcher.get_dispatcher", lambda: dispatcher)
    return dispatcher


def _days(*minutes):
    return {"status": "success", "data": {"days": [{"date": f"2026-12-{n + 1:02d}", "minutes": m}
                                                   for n, m in enumerate(minutes)], "gap_minutes": 20}}


def test_no_directing_time_leaves_the_arm_formula_unchanged(monkeypatch, no_arm):
    _serve(monkeypatch, _days())
    assert infs.calculate_ai_productivity_boost("u", None) == (_ARM_ONLY, 0)


def test_a_failed_read_leaves_the_arm_formula_unchanged(monkeypatch, no_arm):
    _serve(monkeypatch, {"status": "error", "error": "not registered"})
    assert infs.calculate_ai_productivity_boost("u", None) == (_ARM_ONLY, 0)


def test_each_day_counts_up_to_the_cap(monkeypatch, no_arm):
    # 869.8 counts as 240; 120 as 120: (240 + 120) / 14 days / 240 = 10.71
    dispatcher = _serve(monkeypatch, _days(869.8, 120.0))
    component, days = infs._directing_component("u", None)
    assert (component, days) == (round(360 / 14 / 240 * 100, 2), 2)
    assert dispatcher.calls == [("sys.v1.directing.daily_minutes", {"window_days": 14}, ["directing.read"])]


def test_the_cap_every_day_scores_100_and_blends_half_and_half(monkeypatch, no_arm):
    _serve(monkeypatch, _days(*([300.0] * 14)))
    score, data_points = infs.calculate_ai_productivity_boost("u", None)
    assert score == round(_ARM_ONLY * 0.5 + 100.0 * 0.5, 2)
    assert data_points == 14
