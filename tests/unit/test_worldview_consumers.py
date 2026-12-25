"""WORLDVIEW_AND_KNOWLEDGE_SPEC phase C: what reads held positions.

The planner gets a short block of the positions the person holds (decision 4); the drafter gets the held ones, which a
draft may argue, and the denied ones, which it never may (§4.4). Proposed, skipped and abandoned positions reach
neither: nothing is used until the person holds it (decision 2).
"""
from __future__ import annotations

import uuid
from datetime import date, datetime, timezone

import pytest

from apps.agent.agents import runtime_extensions as rx
from apps.masterplan.services import draft_service as ds
from apps.masterplan.services import worldview as wv
from apps.masterplan.worldview import Position

pytestmark = pytest.mark.app_profile


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def _position(db, owner, statement, status, developed=None):
    db.add(Position(user_id=uuid.UUID(owner), statement=statement, position_key=wv.position_key(statement),
                    status=status, source="writing", last_developed=developed,
                    decided_at=datetime.now(timezone.utc)))
    db.commit()


def _every_kind(db, owner):
    _position(db, owner, "Execution beats perfection every single time.", "held", date(2025, 3, 1))
    _position(db, owner, "AI doesn't replace thinking; it enhances it.", "held", date(2025, 6, 1))
    _position(db, owner, "The future belongs to the fastest learners.", "denied")
    _position(db, owner, "Going viral isn't magic; it's execution.", "skipped")
    _position(db, owner, "Prompt-based learning is a trap.", "proposed")
    _position(db, owner, "Traditional schooling is enough.", "abandoned")


def test_the_planner_block_lists_held_positions_only(db_session, owner):
    _every_kind(db_session, owner)
    block = wv.planner_context(db_session, owner)["block"]
    assert block.startswith("POSITIONS THE USER HOLDS")
    lines = block.splitlines()[1:]
    # Most recently developed first.
    assert lines == ["- AI doesn't replace thinking; it enhances it.", "- Execution beats perfection every single time."]
    for absent in ("fastest learners", "viral", "Prompt-based", "schooling"):
        assert absent not in block


def test_no_held_positions_no_block(db_session, owner):
    _position(db_session, owner, "Prompt-based learning is a trap.", "proposed")
    assert wv.planner_context(db_session, owner) == {"block": ""}


def test_the_planner_block_is_capped(db_session, owner):
    for i in range(30):
        _position(db_session, owner, f"Position number {i} is one the person holds and argues often.", "held")
    block = wv.planner_context(db_session, owner)["block"]
    assert len(block) <= wv.PLANNER_BLOCK_CAP + 40
    assert block.splitlines()[-1] == "- (and more, not listed)"
    assert len(block.splitlines()) - 2 <= wv.PLANNER_POSITIONS


def test_the_block_reaches_the_planner_through_its_job(monkeypatch, db_session, owner):
    import AINDY.platform_layer.registry as registry

    _every_kind(db_session, owner)
    from apps.masterplan import bootstrap

    monkeypatch.setattr(registry, "get_job", lambda name: (
        lambda **kw: bootstrap._worldview_context(**kw)) if name == "masterplan.worldview_context" else None)
    block = rx._build_domain_block("masterplan.worldview_context", owner, db_session)
    assert "POSITIONS THE USER HOLDS" in block and "Execution beats perfection" in block
    assert "masterplan.worldview_context" in open(rx.__file__, encoding="utf-8").read()


def test_the_drafter_is_given_held_and_rejected_positions(db_session, owner):
    _every_kind(db_session, owner)
    seen = {}

    def complete(brief, context):
        seen["context"] = context
        return "# Draft\n\nText."

    ds.write_draft(db_session, uuid.UUID(owner), brief="An article on execution", complete=complete)
    context = seen["context"]
    held, _, rejected = context.partition("POSITIONS THE PERSON REJECTED")
    assert "POSITIONS THE PERSON HOLDS" in held and "Execution beats perfection" in held
    assert "fastest learners" in rejected and "fastest learners" not in held
    for absent in ("viral", "Prompt-based", "schooling"):
        assert absent not in context
    assert "POSITIONS THE PERSON HOLDS" in ds._SYSTEM


def test_a_draft_without_positions_is_unchanged(db_session, owner):
    seen = {}
    ds.write_draft(db_session, uuid.UUID(owner), brief="b",
                   complete=lambda brief, context: seen.setdefault("context", context) and "# D\n\nT.")
    assert "POSITIONS" not in seen["context"]
