"""WORLDVIEW_AND_KNOWLEDGE_SPEC phase A (decisions taken by the owner, 2026-12-23).

A position is one sentence the person holds. Proposed (phase B) or stated, decided only by the person: held, denied
or skipped. A held one can be abandoned and is kept; a denied one is never proposed or used again, reworded or not.
Feeds the loop, never the score.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

import pytest

from apps.masterplan.services import worldview as wv
from apps.masterplan.worldview import Position

pytestmark = pytest.mark.app_profile


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def _propose(db, owner, statement):
    """Phase B writes proposals; here, by hand."""
    row = Position(user_id=uuid.UUID(owner), statement=statement, position_key=wv.position_key(statement),
                   status="proposed", source="writing")
    db.add(row)
    db.commit()
    return str(row.id)


def test_a_stated_position_is_held_at_once(db_session, owner):
    view = wv.state(db_session, owner, "  Capability is not a   product. ")
    assert view["status"] == "held" and view["source"] == "stated" and view["statement"] == "Capability is not a product."
    assert [p["statement"] for p in wv.overview(db_session, owner)["held"]] == ["Capability is not a product."]


def test_a_proposal_is_decided_only_once(db_session, owner):
    pid = _propose(db_session, owner, "Approval alone is not governance")
    assert wv.decide(db_session, owner, pid, "held")["status"] == "held"
    with pytest.raises(ValueError):
        wv.decide(db_session, owner, pid, "denied")
    with pytest.raises(ValueError):
        wv.decide(db_session, owner, _propose(db_session, owner, "x y z words"), "maybe")


def test_a_denied_position_is_recognised_reworded(db_session, owner):
    pid = _propose(db_session, owner, "Commitment creates responsibility")
    wv.decide(db_session, owner, pid, "denied")
    assert wv.is_refused(db_session, owner, "A commitment always creates responsibility.")
    assert not wv.is_refused(db_session, owner, "Something else entirely")
    overview = wv.overview(db_session, owner)
    assert overview["denied_count"] == 1 and overview["proposed"] == [] and overview["held"] == []


def test_a_denial_is_recognised_in_other_word_forms(db_session, owner):
    # The first live check (2026-12-24) missed exactly this: same words, other forms.
    pid = _propose(db_session, owner, "Remote work makes writing the main way teams think.")
    wv.decide(db_session, owner, pid, "denied")
    assert wv.is_refused(db_session, owner, "Working remotely makes writing the main way a team thinks.")
    assert not wv.is_refused(db_session, owner, "Small teams beat large ones when the work is new.")


def test_stating_a_reworded_denial_holds_it(db_session, owner):
    pid = _propose(db_session, owner, "Remote work makes writing the main way teams think.")
    wv.decide(db_session, owner, pid, "denied")
    view = wv.state(db_session, owner, "Working remotely makes writing the main way a team thinks.")
    assert view["id"] == pid and view["status"] == "held"
    assert not wv.is_refused(db_session, owner, "Remote work makes writing the main way teams think.")


def test_the_persons_word_outranks_a_denial(db_session, owner):
    pid = _propose(db_session, owner, "Commitment creates responsibility")
    wv.decide(db_session, owner, pid, "denied")
    view = wv.state(db_session, owner, "Commitment creates responsibility")
    assert view["id"] == pid and view["status"] == "held"


def test_abandoned_is_kept_and_can_be_held_again(db_session, owner):
    pid = wv.state(db_session, owner, "Ship weekly")["id"]
    assert wv.abandon(db_session, owner, pid)["status"] == "abandoned"
    overview = wv.overview(db_session, owner)
    assert overview["held"] == [] and [p["id"] for p in overview["abandoned"]] == [pid]
    assert wv.hold_again(db_session, owner, pid)["status"] == "held"
    with pytest.raises(ValueError):
        wv.hold_again(db_session, owner, pid)


def test_refusals(db_session, owner):
    for bad in ("", "   ", "a" * 301, "a an"):
        with pytest.raises(ValueError):
            wv.state(db_session, owner, bad)
    pid = wv.state(db_session, owner, "Mine alone")["id"]
    with pytest.raises(LookupError):
        wv.abandon(db_session, str(uuid.uuid4()), pid)  # someone else's
    with pytest.raises(LookupError):
        wv.decide(db_session, owner, "not-a-uuid", "held")


# ── decision 5: never the score ─────────────────────────────────────────────────────────────────────────────────────
#
# Only these modules may read positions. Phase C (the planner block, the drafter's lists) adds to this list
# deliberately; a scoring, ranking or goal-measuring module never does.
ALLOWED = {
    "apps/masterplan/worldview.py",
    "apps/masterplan/models.py",
    "apps/masterplan/services/worldview.py",
    "apps/masterplan/services/worldview_reader.py",  # phase B: proposes from writing
    "apps/masterplan/services/worldview_challenges.py",  # phase D: later positions against earlier ones
    "apps/masterplan/routes/worldview_router.py",
    "apps/masterplan/bootstrap.py",  # phase C: registers the planner's block
    "apps/masterplan/services/draft_service.py",  # phase C: the drafter's lists
}
_IMPORT = re.compile(r"apps\.masterplan(\.services)?\.worldview\b|\bPositionEvidence\b|\bfrom apps\.masterplan\.worldview\b"
                     r"|from apps\.masterplan\.services import [^\n]*\bworldview\b")


def test_nothing_that_scores_reads_positions():
    root = Path(__file__).resolve().parents[2]
    readers = {
        p.relative_to(root).as_posix()
        for p in (root / "apps").rglob("*.py")
        if _IMPORT.search(p.read_text(encoding="utf-8"))
    }
    assert readers <= ALLOWED, f"positions read outside the allowed modules: {sorted(readers - ALLOWED)}"


# ── routes ──────────────────────────────────────────────────────────────────────────────────────────────────────────

def _as(app, uid):
    from AINDY.services.auth_service import get_current_user

    app.dependency_overrides[get_current_user] = lambda: {"sub": uid, "is_admin": False}


def _body(response):
    data = response.json()
    return data.get("data", data)


def test_the_state_and_read_routes(app, client, mock_db, owner):
    _as(app, owner)
    response = client.post("/apps/positions", json={"statement": "Capability is not a product"})
    assert response.status_code == 200, response.text[:300]
    assert _body(response)["status"] == "held"
    assert client.post("/apps/positions", json={"statement": ""}).status_code == 422
    response = client.get("/apps/positions")
    assert response.status_code == 200, response.text[:300]


def test_the_decide_and_abandon_routes(app, client, mock_db, owner):
    # Success first: a refused request rolls the shared test session back.
    pid = _propose(mock_db, owner, "Approval alone is not governance")
    _as(app, owner)
    response = client.post(f"/apps/positions/{pid}/decide", json={"decision": "held"})
    assert response.status_code == 200, response.text[:300]
    assert _body(response)["status"] == "held"


def test_another_persons_position_answers_404(app, client, mock_db, owner):
    pid = _propose(mock_db, owner, "Approval alone is not governance")
    _as(app, str(uuid.uuid4()))
    assert client.post(f"/apps/positions/{pid}/decide", json={"decision": "held"}).status_code == 404


def test_the_abandon_and_hold_routes(app, client, mock_db, owner):
    pid = wv.state(mock_db, owner, "Ship weekly")["id"]
    _as(app, owner)
    response = client.post(f"/apps/positions/{pid}/abandon")
    assert response.status_code == 200, response.text[:300]
    assert _body(response)["status"] == "abandoned"
