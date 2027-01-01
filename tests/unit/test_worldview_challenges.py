"""WORLDVIEW_AND_KNOWLEDGE_SPEC phase D: a later position that pushes against an earlier one is put to the person.

The model call is replaced; what is tested is which positions are compared, what an answer may record, and that
nothing changes state until the person decides.
"""
from __future__ import annotations

import json
import uuid
from datetime import date, datetime, timedelta, timezone

import pytest

from apps.masterplan.services import worldview as wv
from apps.masterplan.services import worldview_challenges as ch
from apps.masterplan.services import worldview_reader as reader
from apps.masterplan.worldview import Position, PositionChallenge, PositionEvidence

pytestmark = pytest.mark.app_profile

TOOL = "AI is a tool that enhances people"
PARTNER = "AI should be a collaboration partner, not a tool"


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def _position(db, owner, statement, status, argued):
    row = Position(user_id=uuid.UUID(owner), statement=statement, position_key=wv.position_key(statement),
                   status=status, source="writing", first_stated=argued, last_developed=argued)
    db.add(row)
    db.flush()
    db.add(PositionEvidence(position_id=row.id, memory_node_id=f"n-{row.id}", quote=statement, published_on=argued))
    db.commit()
    return row.id


def _pair(db, owner, earlier="held", later="proposed"):
    return (_position(db, owner, TOOL, earlier, date(2025, 3, 25)),
            _position(db, owner, PARTNER, later, date(2025, 12, 26)))


def _answer(monkeypatch, *items, calls=None):
    def fake(messages, *, user_id, db=None, purpose="worldview_read"):
        if calls is not None:
            calls.append((purpose, messages[1]["content"]))
        return json.dumps({"challenges": [{"new": n, "earlier": e, "why": w} for n, e, w in items]}), {}
    monkeypatch.setattr(reader, "_complete", fake)


def _asked(db, owner, monkeypatch, **kw):
    ids = _pair(db, owner, **kw)
    _answer(monkeypatch, ("P2", "P1", "You later say a partner, not a tool."))
    assert ch.find_challenges(db, owner) == {"compared": 2, "added": 1}
    return ids


def _status(db, pid):
    db.expire_all()
    return db.query(Position).filter(Position.id == pid).one().status


def test_a_challenge_is_a_question_and_changes_nothing(monkeypatch, db_session, owner):
    earlier, later = _asked(db_session, owner, monkeypatch)
    overview = wv.overview(db_session, owner)
    asked = overview["challenges"]
    assert [(c["earlier"]["statement"], c["later"]["statement"]) for c in asked] == [(TOOL, PARTNER)]
    assert asked[0]["why"] == "You later say a partner, not a tool."
    assert overview["proposed"] == []  # asked there, not twice
    assert (_status(db_session, earlier), _status(db_session, later)) == ("held", "proposed")


def test_the_model_is_shown_the_dates_and_what_is_new(monkeypatch, db_session, owner):
    _pair(db_session, owner)
    calls = []
    _answer(monkeypatch, calls=calls)
    ch.find_challenges(db_session, owner)
    purpose, content = calls[0]
    assert purpose == "worldview_challenges"
    assert f"P1 (2025-03-25): {TOOL}\nP2 (2025-12-26): {PARTNER}" in content and "NEW: P1, P2" in content


@pytest.mark.parametrize("decision, earlier_status, later_status", [
    ("changed", "abandoned", "held"), ("both", "held", "held"), ("earlier", "held", "skipped")])
def test_each_answer(monkeypatch, db_session, owner, decision, earlier_status, later_status):
    earlier, later = _asked(db_session, owner, monkeypatch)
    cid = wv.overview(db_session, owner)["challenges"][0]["id"]
    assert wv.decide_challenge(db_session, owner, cid, decision)["decision"] == decision
    assert (_status(db_session, earlier), _status(db_session, later)) == (earlier_status, later_status)
    overview = wv.overview(db_session, owner)
    assert overview["challenges"] == []
    if decision == "changed":
        assert overview["abandoned"][0]["replaced_by"] == PARTNER
    with pytest.raises(ValueError, match="no longer open"):
        wv.decide_challenge(db_session, owner, cid, "both")


def test_a_pair_is_asked_about_once_either_way_round(monkeypatch, db_session, owner):
    earlier, _later = _asked(db_session, owner, monkeypatch)
    wv.decide_challenge(db_session, owner, wv.overview(db_session, owner)["challenges"][0]["id"], "both")
    # The earlier one is restated later still, so it is now the newer of the two.
    row = db_session.query(Position).filter(Position.id == earlier).one()
    row.last_developed = date(2026, 6, 1)
    db_session.add(PositionEvidence(position_id=earlier, memory_node_id="again", quote=TOOL,
                                    created_at=datetime.now(timezone.utc) + timedelta(minutes=1)))
    db_session.commit()
    _answer(monkeypatch, ("P2", "P1", "The other way round."))
    assert ch.find_challenges(db_session, owner) == {"compared": 1, "added": 0}


def test_only_a_later_position_in_the_batch_challenges(monkeypatch, db_session, owner):
    _pair(db_session, owner)
    _position(db_session, owner, "Ship weekly and learn from it", "held", date(2025, 12, 26))
    _answer(monkeypatch, ("P1", "P2", "earlier against later"), ("P3", "P2", "the same day"), ("P2", "P9", "no such one"),
            ("P2", "P2", "itself"), ("P2", "P1", ""))
    assert ch.find_challenges(db_session, owner) == {"compared": 3, "added": 0}
    assert db_session.query(PositionChallenge).count() == 0


def test_a_question_waits_until_the_earlier_one_is_held(monkeypatch, db_session, owner):
    earlier, _later = _asked(db_session, owner, monkeypatch, earlier="proposed")
    overview = wv.overview(db_session, owner)
    assert overview["challenges"] == [] and len(overview["proposed"]) == 2
    wv.decide(db_session, owner, earlier, "held")
    overview = wv.overview(db_session, owner)
    assert len(overview["challenges"]) == 1 and overview["proposed"] == []


def test_a_later_one_the_person_denied_challenges_nothing(monkeypatch, db_session, owner):
    _earlier, later = _asked(db_session, owner, monkeypatch)
    cid = wv.overview(db_session, owner)["challenges"][0]["id"]
    wv.decide(db_session, owner, later, "denied")
    assert wv.overview(db_session, owner)["challenges"] == []
    with pytest.raises(ValueError):
        wv.decide_challenge(db_session, owner, cid, "changed")


def test_compared_once_then_only_after_new_evidence(monkeypatch, db_session, owner):
    _earlier, later = _pair(db_session, owner)
    calls = []
    _answer(monkeypatch, calls=calls)
    ch.find_challenges(db_session, owner)
    assert ch.due(db_session, owner) == []
    assert ch.find_challenges(db_session, owner) == {"compared": 0, "added": 0} and len(calls) == 1
    db_session.add(PositionEvidence(position_id=later, memory_node_id="new", quote=PARTNER,
                                    created_at=datetime.now(timezone.utc) + timedelta(minutes=1)))
    db_session.commit()
    assert ch.due(db_session, owner) == [later]


def test_the_catalogue_is_worked_through_a_batch_at_a_time(monkeypatch, db_session, owner):
    ids = [_position(db_session, owner, f"Claim about {w}", "held", date(2025, i, 1))
           for i, w in enumerate(("apples", "bridges", "candles"), start=1)]
    calls = []
    _answer(monkeypatch, calls=calls)
    assert ch.find_challenges(db_session, owner, limit=2)["compared"] == 2
    assert ch.due(db_session, owner) == [ids[2]]
    assert ch.find_challenges(db_session, owner, limit=2)["compared"] == 1
    assert "NEW: P3" in calls[1][1]


def test_one_position_alone_costs_no_call(monkeypatch, db_session, owner):
    _position(db_session, owner, TOOL, "held", date(2025, 3, 25))
    calls = []
    _answer(monkeypatch, calls=calls)
    assert ch.find_challenges(db_session, owner) == {"compared": 1, "added": 0} and calls == []


def test_a_bad_answer_leaves_the_batch_due(monkeypatch, db_session, owner):
    _pair(db_session, owner)
    monkeypatch.setattr(reader, "_complete", lambda *a, **k: ('{"positions": []}', {}))
    with pytest.raises(ValueError):
        ch.find_challenges(db_session, owner)
    assert len(ch.due(db_session, owner)) == 2


def test_another_person_cannot_answer(monkeypatch, db_session, owner):
    _asked(db_session, owner, monkeypatch)
    cid = wv.overview(db_session, owner)["challenges"][0]["id"]
    with pytest.raises(LookupError):
        wv.decide_challenge(db_session, str(uuid.uuid4()), cid, "both")
    with pytest.raises(LookupError):
        wv.decide_challenge(db_session, owner, "not-a-uuid", "both")
    with pytest.raises(ValueError):
        wv.decide_challenge(db_session, owner, cid, "maybe")


def test_the_route(app, client, mock_db, owner, monkeypatch):
    from AINDY.services.auth_service import get_current_user

    _asked(mock_db, owner, monkeypatch)
    app.dependency_overrides[get_current_user] = lambda: {"sub": owner, "is_admin": False}
    # Not read through GET first: a request without a write rolls the shared test session back.
    cid = wv.overview(mock_db, owner)["challenges"][0]["id"]
    response = client.post(f"/apps/positions/challenges/{cid}/decide", json={"decision": "changed"})
    assert response.status_code == 200, response.text[:300]
    body = response.json()
    assert body.get("data", body)["earlier"]["status"] == "abandoned"
    assert client.post(f"/apps/positions/challenges/{uuid.uuid4()}/decide",
                       json={"decision": "both"}).status_code == 404
