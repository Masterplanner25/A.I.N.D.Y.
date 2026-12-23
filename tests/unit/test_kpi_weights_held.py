"""KPI weights held at the defaults (owner, 2026-12-22, INFINITY_SCORE_MODEL.md §9.7).

The learning rewarded whichever loop decision kept coming true, not what matters, and once held
`ai_productivity_boost` at the 0.05 floor for weeks. While held: the master is composed with the defaults even for
a user with a learned row, and adapting reads and writes nothing.
"""

from __future__ import annotations

import uuid

import pytest

import apps.analytics.services.integration.dependency_adapter as adapter
from apps.analytics.services.scoring import kpi_weight_service as kws
from apps.analytics.user_score import KPI_WEIGHTS

pytestmark = pytest.mark.app_profile

LOPSIDED = {"execution_speed_weight": 0.425, "decision_efficiency_weight": 0.425,
            "ai_productivity_boost_weight": 0.05, "focus_quality_weight": 0.05, "masterplan_progress_weight": 0.05}


def _learned_row(db, uid):
    row = kws.get_or_create_user_weights(db, uid)
    for col, value in LOPSIDED.items():
        setattr(row, col, value)
    row.adapted_count = 218
    db.commit()
    return row


def test_held_by_default():
    assert kws.WEIGHTS_HELD is True


def test_effective_weights_are_the_defaults_despite_a_learned_row(db_session):
    uid = str(uuid.uuid4())
    _learned_row(db_session, uid)
    assert kws.get_effective_weights(db_session, uid) == KPI_WEIGHTS


def test_adapt_reads_and_writes_nothing(db_session, monkeypatch):
    uid = str(uuid.uuid4())
    row = _learned_row(db_session, uid)

    def boom(**kw):
        raise AssertionError("held weights must not read the loop's decisions")

    monkeypatch.setattr(adapter, "list_strategy_accuracy_adjustments", boom)
    monkeypatch.setattr(adapter, "list_recent_feedback_rows", boom)
    result = kws.adapt_kpi_weights(db_session, uid)
    assert result["status"] == "held"
    assert result["weights"] == KPI_WEIGHTS
    db_session.refresh(row)
    assert row.adapted_count == 218
    assert row.ai_productivity_boost_weight == pytest.approx(0.05)


def test_the_learned_row_is_used_again_only_if_the_hold_is_lifted(db_session, monkeypatch):
    uid = str(uuid.uuid4())
    _learned_row(db_session, uid)
    monkeypatch.setattr(kws, "WEIGHTS_HELD", False)
    assert kws.get_effective_weights(db_session, uid)["ai_productivity_boost"] == pytest.approx(0.05)
