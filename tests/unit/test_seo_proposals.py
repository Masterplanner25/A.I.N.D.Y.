"""AGENT_DOMAIN_ACCESS_SPEC §11.1 (owner, 2026-12-22): the agent reads a saved SEO draft and proposes an edit.

Two kinds: a new title, and a phrase to link to one of the owner's own published pieces (authority, in the owner's
definition). Reading makes no paid call. Nothing changes until the owner accepts; accepting edits the saved draft and
keeps what it replaced. A dismissed proposal is not made again, an open one goes stale when the draft moves under it,
and three wait per draft at most.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from apps.rippletrace.drop import DropPointDB
from apps.search.models.seo_draft import SeoDraft, SeoProposal
from apps.search.services import draft_service
from apps.search.services import seo_proposals as sp

pytestmark = pytest.mark.app_profile

USER = uuid.uuid4()
TEXT = ("Accountability is the thread through every essay in this series.\n\n"
        "The Duality of Progress argued that speed without direction is drift. Here the claim is narrower.")


def _piece(db, title, url, owner=USER, when=datetime(2026, 5, 1)):
    db.add(DropPointDB(id=f"dp-{uuid.uuid4().hex[:10]}", title=title, platform="DEV", url=url, core_themes="",
                       tagged_entities="", intent="published", user_id=owner, date_dropped=when))
    db.commit()


@pytest.fixture
def draft(db_session):
    _piece(db_session, "The Duality of Progress", "https://dev.to/me/duality-of-progress-1a2b")
    _piece(db_session, "The Duality of Progress", "https://medium.com/@me/duality-9z", when=datetime(2026, 5, 3))
    _piece(db_session, "Their Piece", "https://dev.to/them/theirs", owner=uuid.uuid4())
    made = draft_service.create_draft(db_session, user_id=USER, name="Ethics and Accountability", content=TEXT,
                                      title="Ethics")
    return made["id"]


def _link(**extra):
    return {"draft": "Ethics and Accountability", "kind": "own_link", "phrase": "The Duality of Progress",
            "piece": "The Duality of Progress", "why": "The draft leans on that essay's claim.", **extra}


def test_reading_a_draft_is_its_stored_state_and_makes_no_paid_call(db_session, draft, monkeypatch):
    import apps.rippletrace.services.own_links as own_links

    def no_embedding(*a, **k):
        raise AssertionError("seo.read_draft must not embed")

    monkeypatch.setattr(own_links, "_similar_chunks", no_embedding)
    out = sp.read_draft(db_session, USER, {"draft": "ethics and accountability"})
    assert out["found"] is True
    d = out["draft"]
    assert d["id"] == draft and d["title"] == "Ethics" and d["text"] == TEXT and d["published"] is False
    assert d["links_to_own_pieces"] == [] and d["findings"] == []
    assert sp.read_draft(db_session, uuid.uuid4(), {"draft": draft}) == {"found": False, "draft": None}


def test_an_own_link_names_the_piece_and_changes_nothing(db_session, draft):
    out = sp.propose(db_session, USER, _link())
    assert out["proposed"] is True
    row = db_session.get(SeoProposal, out["proposal_id"])
    # Named by title, the earliest copy's address is used.
    assert row.change == {"phrase": "The Duality of Progress", "piece_title": "The Duality of Progress",
                          "piece_key": row.change["piece_key"], "url": "https://dev.to/me/duality-of-progress-1a2b"}
    assert db_session.get(SeoDraft, draft).content == TEXT


@pytest.mark.parametrize("args, says", [
    (_link(kind="section"), "kind is title or own_link"),
    (_link(why=""), "say why"),
    (_link(phrase="velocity"), "exactly once"),  # not in the draft as written
    (_link(phrase="the"), "exactly once"),
    (_link(piece="Their Piece"), "one of the user's published pieces"),
    (_link(draft="Nope"), "no such draft"),
    ({"draft": "Ethics and Accountability", "kind": "title", "title": "Ethics", "why": "w"}, "already the draft's"),
])
def test_what_cannot_be_proposed_is_refused_with_a_reason(db_session, draft, args, says):
    out = sp.propose(db_session, USER, args)
    assert out["proposed"] is False and says in out["reason"]
    assert db_session.query(SeoProposal).count() == 0


def test_a_piece_already_linked_and_a_published_draft_are_refused(db_session, draft):
    row = db_session.get(SeoDraft, draft)
    row.content = TEXT + "\n\nSee [it](https://medium.com/@me/duality-9z)."
    db_session.commit()
    assert "already links to" in sp.propose(db_session, USER, _link())["reason"]
    row.published_url = "https://dev.to/me/ethics"
    db_session.commit()
    assert "is published" in sp.propose(db_session, USER, _link())["reason"]


def test_accepting_a_link_edits_the_draft_and_keeps_what_it_replaced(db_session, draft):
    pid = sp.propose(db_session, USER, _link())["proposal_id"]
    out = sp.accept(db_session, USER, pid)
    expected = TEXT.replace("The Duality of Progress",
                            "[The Duality of Progress](https://dev.to/me/duality-of-progress-1a2b)", 1)
    assert out["draft"]["content"] == expected
    db_session.expire_all()
    assert db_session.get(SeoDraft, draft).content == expected
    row = db_session.get(SeoProposal, pid)
    assert row.status == "accepted" and row.replaced == "The Duality of Progress"
    # Now linked, the same piece is not proposed again.
    assert "already links to" in sp.propose(db_session, USER, _link())["reason"]


def test_accepting_a_title_sets_it_and_keeps_the_old_one(db_session, draft):
    pid = sp.propose(db_session, USER, {"draft": draft, "kind": "title", "title": "Accountability Is the Thread",
                                        "why": "The title should name the claim."})["proposal_id"]
    sp.accept(db_session, USER, pid)
    db_session.expire_all()
    assert db_session.get(SeoDraft, draft).title == "Accountability Is the Thread"
    assert db_session.get(SeoProposal, pid).replaced == "Ethics"


def test_a_proposal_goes_stale_when_the_draft_moves_under_it(db_session, draft):
    link = sp.propose(db_session, USER, _link())["proposal_id"]
    title = sp.propose(db_session, USER, {"draft": draft, "kind": "title", "title": "New", "why": "w"})["proposal_id"]
    draft_service.update_draft(db_session, user_id=USER, draft_id=draft, title="Changed by hand",
                               content=TEXT.replace("The Duality of Progress", "my earlier essay"))
    assert sp.for_draft(db_session, USER, draft)["proposals"] == []
    assert {db_session.get(SeoProposal, i).status for i in (link, title)} == {"stale"}
    with pytest.raises(sp.SeoProposalRefused, match="already stale"):
        sp.accept(db_session, USER, link)


def test_dismissed_stays_dismissed_and_three_wait_at_most(db_session, draft):
    pid = sp.propose(db_session, USER, _link())["proposal_id"]
    sp.dismiss(db_session, USER, pid, note="not that one")
    again = sp.propose(db_session, USER, _link())
    assert again["proposed"] is False and "not that one" in again["reason"]
    for n in range(3):
        assert sp.propose(db_session, USER, {"draft": draft, "kind": "title", "title": f"T{n}", "why": "w"})["proposed"]
    fourth = sp.propose(db_session, USER, {"draft": draft, "kind": "title", "title": "T3", "why": "w"})
    assert fourth["proposed"] is False and "3 proposals already wait" in fourth["reason"]
    assert sp.waiting(db_session, USER) == {"waiting": 3}


def test_only_the_owner_answers(db_session, draft):
    pid = sp.propose(db_session, USER, _link())["proposal_id"]
    with pytest.raises(LookupError):
        sp.accept(db_session, uuid.uuid4(), pid)
    with pytest.raises(LookupError):
        sp.dismiss(db_session, uuid.uuid4(), pid)


def test_deleting_the_draft_takes_its_proposals(db_session, draft):
    sp.propose(db_session, USER, _link())
    assert draft_service.delete_draft(db_session, user_id=USER, draft_id=draft) is True
    assert db_session.query(SeoProposal).count() == 0


def test_the_agent_is_shown_what_it_proposed(db_session, draft):
    from apps.search.services.agent_context import planning_summary

    sp.propose(db_session, USER, _link())
    gone = sp.propose(db_session, USER, {"draft": draft, "kind": "title", "title": "Old Idea", "why": "w"})
    sp.dismiss(db_session, USER, gone["proposal_id"], note="no")
    block = planning_summary(user_id=USER, db=db_session)["block"]
    assert "Your SEO proposals waiting for the user" in block
    assert "link 'The Duality of Progress' to 'The Duality of Progress'" in block
    assert "title 'Old Idea'; said: no" in block


def test_the_routes(client, app, db_session, draft):
    from AINDY.services.auth_service import get_current_user

    pid = sp.propose(db_session, USER, _link())["proposal_id"]
    gone = sp.propose(db_session, USER, {"draft": draft, "kind": "title", "title": "X", "why": "w"})["proposal_id"]
    # HTTP last: a pipeline request on the unit DB empties the test's rows.
    app.dependency_overrides[get_current_user] = lambda: {"sub": str(USER), "is_admin": False}
    listed = client.get(f"/apps/seo/drafts/{draft}/proposals")
    assert listed.status_code == 200, listed.text
    assert {p["id"] for p in listed.json()["proposals"]} == {pid, gone}
