"""AGENT_DOMAIN_ACCESS_SPEC §11.2 (owner, 2026-12-22): the agent reads the owner's pieces and proposes a change.

Reading is stored data only. Three kinds of proposal, each answered beside its piece: a link to add (accepting makes
a task, since the owner edits the piece on its platform), share drafts for an older piece (accepting queues them), and
a citation to check (accepting runs the verifier, so the page decides). A dismissed proposal is not made again, an
open one goes stale when its subject changes, and five wait at most.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from apps.rippletrace.container import ContainerDB
from apps.rippletrace.drop import DropPointDB, PingDB
from apps.rippletrace.ripple_proposal import RippleProposal
from apps.rippletrace.services import ripple_proposals as rp
from apps.tasks.models import Task

pytestmark = pytest.mark.app_profile

USER = uuid.uuid4()


def _piece(db, title, url, *, when, links=None, series="", share="skipped", text="Body text.", owner=USER):
    row = DropPointDB(id=f"dp-{uuid.uuid4().hex[:10]}", title=title, platform="DEV", url=url, core_themes="ethics",
                      tagged_entities=series, intent="published", user_id=owner, date_dropped=when,
                      content_links=links if links is not None else [], content_text=text,
                      content_hash=uuid.uuid4().hex, share_drafts=share)
    db.add(row)
    db.commit()
    return row


@pytest.fixture
def pieces(db_session):
    db_session.add(ContainerDB(user_id=USER, name="Ethics Series", normalized="ethics series", status="confirmed"))
    one = _piece(db_session, "Ethics Part One", "https://dev.to/me/one", when=datetime(2026, 1, 1), series="Ethics Series")
    two = _piece(db_session, "Ethics Part Two", "https://dev.to/me/two", when=datetime(2026, 2, 1),
                 series="Ethics Series", links=["https://dev.to/me/one"])
    lone = _piece(db_session, "A Lone Essay", "https://dev.to/me/lone", when=datetime(2026, 3, 1), share="made")
    _piece(db_session, "Their Piece", "https://dev.to/them/x", when=datetime(2026, 1, 5), owner=uuid.uuid4())
    db_session.commit()
    return {"one": one.id, "two": two.id, "lone": lone.id}


def _link(**extra):
    return {"kind": "link", "piece": "Ethics Part One", "to": "Ethics Part Two",
            "why": "The earlier part has no What's Next link to the next one.", **extra}


def test_reading_a_piece_is_stored_data(db_session, pieces):
    out = rp.read_piece(db_session, USER, {"piece": "ethics part two"})
    assert out["found"] is True
    p = out["piece"]
    assert p["id"] == pieces["two"] and p["text"] == "Body text." and p["share_drafts"] == "skipped"
    assert [x["title"] for x in p["links_to"]] == ["Ethics Part One"]
    assert p["series"] == [{"name": "Ethics Series", "position": 2, "of": 2, "previous": "Ethics Part One",
                            "previous_links_here": False, "next": None, "links_to_next": False}]
    assert rp.read_piece(db_session, uuid.uuid4(), {"piece": pieces["two"]}) == {"found": False, "piece": None}


def test_finding_pieces_by_series_words_and_orphans(db_session, pieces):
    assert [p["title"] for p in rp.find_pieces(db_session, USER, {"series": "Ethics Series"})["pieces"]] == [
        "Ethics Part Two", "Ethics Part One"]
    assert [p["title"] for p in rp.find_pieces(db_session, USER, {"text": "lone"})["pieces"]] == ["A Lone Essay"]
    # Part One is linked from Part Two; the other two are linked from nothing of theirs.
    assert {p["title"] for p in rp.find_pieces(db_session, USER, {"orphans": True})["pieces"]} == {
        "Ethics Part Two", "A Lone Essay"}


@pytest.mark.parametrize("args, says", [
    (_link(kind="rewrite"), "kind is link, share_drafts or citation"),
    (_link(why=""), "say why"),
    (_link(piece="Nope"), "no such piece"),
    (_link(to="Their Piece"), "must be one of the user's"),
    (_link(to="Ethics Part One"), "cannot link to itself"),
    ({"kind": "link", "piece": "Ethics Part Two", "to": "Ethics Part One", "why": "w"}, "already links to"),
    ({"kind": "share_drafts", "piece": "A Lone Essay", "why": "w"}, "share drafts already written"),
    ({"kind": "citation", "piece": "A Lone Essay", "url": "https://dev.to/me/one", "why": "w"}, "one of the user's own"),
    ({"kind": "citation", "piece": "A Lone Essay", "url": "not a url", "why": "w"}, "needs the address"),
])
def test_what_cannot_be_proposed_is_refused_with_a_reason(db_session, pieces, args, says):
    out = rp.propose(db_session, USER, args)
    assert out["proposed"] is False and says in out["reason"]
    assert db_session.query(RippleProposal).count() == 0


def test_accepting_a_link_makes_a_task_with_both_addresses(db_session, pieces):
    pid = rp.propose(db_session, USER, _link())["proposal_id"]
    out = rp.accept(db_session, USER, pid)
    assert out["status"] == "accepted" and out["result"]["task_id"]
    task = db_session.query(Task).filter(Task.id == int(out["result"]["task_id"])).one()
    assert task.name == 'Link "Ethics Part One" to "Ethics Part Two": https://dev.to/me/two'


def test_accepting_share_drafts_queues_them(db_session, pieces):
    pid = rp.propose(db_session, USER, {"kind": "share_drafts", "piece": "Ethics Part One",
                                        "why": "The first part was never shared."})["proposal_id"]
    out = rp.accept(db_session, USER, pid)
    assert out["result"]["queued"] is True
    db_session.expire_all()
    assert db_session.get(DropPointDB, pieces["one"]).share_drafts is None  # due: the next run writes them


def test_accepting_a_citation_lets_the_page_decide(db_session, pieces, monkeypatch):
    from apps.rippletrace.services import citation_record

    monkeypatch.setattr(citation_record, "_check", lambda url, **k: ("verified", "the page links the piece", "A Page"))
    pid = rp.propose(db_session, USER, {"kind": "citation", "piece": "A Lone Essay", "url": "https://example.com/p",
                                        "why": "Seen while researching: it quotes the essay."})["proposal_id"]
    out = rp.accept(db_session, USER, pid)
    assert out["result"]["verification"] == "verified"
    assert db_session.query(PingDB).filter(PingDB.drop_point_id == pieces["lone"]).count() == 1

    monkeypatch.setattr(citation_record, "_check", lambda url, **k: ("rejected", "no reference to the piece", None))
    pid = rp.propose(db_session, USER, {"kind": "citation", "piece": "A Lone Essay", "url": "https://example.com/q",
                                        "why": "w"})["proposal_id"]
    out = rp.accept(db_session, USER, pid)
    assert out["status"] == "accepted" and out["result"]["verification"] == "rejected"


def test_stale_dismissed_and_at_most_five(db_session, pieces):
    pid = rp.propose(db_session, USER, _link())["proposal_id"]
    rp.dismiss(db_session, USER, pid, note="not that footer")
    again = rp.propose(db_session, USER, _link())
    assert again["proposed"] is False and "not that footer" in again["reason"]

    share = rp.propose(db_session, USER, {"kind": "share_drafts", "piece": "Ethics Part One", "why": "w"})["proposal_id"]
    db_session.get(DropPointDB, pieces["one"]).share_drafts = "made"
    db_session.commit()
    assert rp.for_user(db_session, USER)["proposals"] == []
    assert db_session.get(RippleProposal, share).status == "stale"

    for n in range(5):
        assert rp.propose(db_session, USER, {"kind": "citation", "piece": "A Lone Essay",
                                             "url": f"https://example.com/{n}", "why": "w"})["proposed"]
    sixth = rp.propose(db_session, USER, {"kind": "citation", "piece": "A Lone Essay", "url": "https://example.com/6",
                                          "why": "w"})
    assert sixth["proposed"] is False and "5 proposals already wait" in sixth["reason"]
    assert rp.waiting(db_session, USER) == {"waiting": 5}


def test_only_the_owner_answers(db_session, pieces):
    pid = rp.propose(db_session, USER, _link())["proposal_id"]
    with pytest.raises(LookupError):
        rp.accept(db_session, uuid.uuid4(), pid)


def test_the_agent_is_shown_what_it_proposed(db_session, pieces):
    from apps.rippletrace.services.agent_context import planning_summary

    rp.propose(db_session, USER, _link())
    gone = rp.propose(db_session, USER, {"kind": "share_drafts", "piece": "Ethics Part One", "why": "w"})
    rp.dismiss(db_session, USER, gone["proposal_id"], note="old news")
    block = planning_summary(user_id=USER, db=db_session)["block"]
    assert "Your RippleTrace proposals waiting for the user" in block
    assert "link 'Ethics Part One' to 'Ethics Part Two'" in block
    assert "share drafts for 'Ethics Part One'; said: old news" in block


def test_the_routes(client, app, db_session, pieces):
    from AINDY.services.auth_service import get_current_user

    pid = rp.propose(db_session, USER, _link())["proposal_id"]
    # HTTP last: a pipeline request on the unit DB empties the test's rows.
    app.dependency_overrides[get_current_user] = lambda: {"sub": str(USER), "is_admin": False}
    listed = client.get("/apps/rippletrace/proposals")
    assert listed.status_code == 200, listed.text
    body = listed.json()
    body = body.get("data", body)
    assert [p["id"] for p in body["proposals"]] == [pid]
