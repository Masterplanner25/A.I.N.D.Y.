"""AGENT_DOMAIN_ACCESS_SPEC §4.2 (phase B): `seo.analyze`, the AI SEO page's own analysis for the agent.

On a saved draft (by name or id) or any text. Structure and own links run by default; answers or claims, one paid
model call each, only when asked and only one per call (a tool step has about 120 s). A user who cannot pay gets a
sentence for that part, not a failed step. Nothing is stored. Only the caller's drafts and pieces are read.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

import apps._shared.provider_keys as provider_keys
import apps.rippletrace.public as rippletrace_public
import apps.rippletrace.services.own_links as own_links
import apps.search.services.article_claims as article_claims_mod
from apps.rippletrace.drop import DropPointDB
from apps.rippletrace.services.own_links import MEMORY_SOURCE
from apps.search.models.seo_draft import SeoDraft, SeoDraftAnalysis
from apps.search.services import draft_service
from apps.search.services import seo_analyze as sa

pytestmark = pytest.mark.app_profile

USER = uuid.uuid4()
TEXT = ("Accountability is the thread through every essay in this series. It was never about speed.\n\n"
        "The Duality of Progress argued that speed without direction is drift. Here the claim is narrower: "
        "direction needs a witness. See https://example.com/elsewhere for the other view.")


def _piece(db, title, url, owner=USER):
    drop_id = f"dp-{uuid.uuid4().hex[:10]}"
    db.add(DropPointDB(id=drop_id, title=title, platform="DEV", url=url, core_themes="", tagged_entities="",
                       intent="published", user_id=owner, date_dropped=datetime(2026, 5, 1)))
    db.commit()
    return drop_id


@pytest.fixture
def setup(db_session, monkeypatch):
    related = _piece(db_session, "The Duality of Progress", "https://dev.to/me/duality-of-progress-1a2b")
    theirs = _piece(db_session, "Their Piece", "https://dev.to/them/theirs", owner=uuid.uuid4())
    made = draft_service.create_draft(db_session, user_id=USER, name="Ethics and Accountability", content=TEXT,
                                      title="Ethics")
    calls = {"embed": 0, "answers": 0, "claims": 0}

    def chunks(db, owner, parts):
        calls["embed"] += 1
        return [{"source": MEMORY_SOURCE, "similarity": 0.81, "content": "speed without direction is drift",
                 "extra": {"drop_point_id": related}},
                {"source": MEMORY_SOURCE, "similarity": 0.9, "content": "x", "extra": {"drop_point_id": theirs}}], None

    def answers(text, *, title=None, user_id=None, db=None):
        calls["answers"] += 1
        return {"answers": [{"question": "What does progress need?"}], "raised": [], "model": "m", "reason": None}

    def claims(text, *, title=None, user_id=None, db=None):
        calls["claims"] += 1
        return {"claims": [{"claim": "speed without direction is drift", "status": "unsourced"}], "reason": None}

    monkeypatch.setattr(own_links, "_similar_chunks", chunks)
    monkeypatch.setattr(rippletrace_public, "article_answers", answers)
    monkeypatch.setattr(article_claims_mod, "article_claims", claims)
    monkeypatch.setattr(provider_keys, "can_pay", lambda *a, **k: True)
    return made["id"], calls


def test_a_draft_by_name_gets_structure_and_own_links_by_default_and_no_model_call(db_session, setup):
    draft_id, calls = setup
    out = sa.analyze(db_session, USER, {"draft": "ethics and accountability"})
    assert out["found"] is True
    assert out["draft"] == {"id": draft_id, "name": "Ethics and Accountability", "title": "Ethics"}
    assert isinstance(out["structure"], dict) and "series" in out["structure"]
    links = out["own_links"]
    # The related piece is offered with its address; another user's piece never is.
    assert [m["title"] for m in links["missing"]] == ["The Duality of Progress"]
    assert links["missing"][0]["url"] == "https://dev.to/me/duality-of-progress-1a2b"
    assert links["other_links"] == ["https://example.com/elsewhere"]
    assert out["answers"] is None and out["claims"] is None and out["refused"] == []
    assert calls == {"embed": 1, "answers": 0, "claims": 0}


def test_any_text_can_be_analysed(db_session, setup):
    out = sa.analyze(db_session, USER, {"text": TEXT, "title": "A new one", "parts": "structure"})
    assert out["found"] is True and out["draft"] is None
    assert out["structure"] is not None and out["own_links"] is None


def test_a_paid_part_runs_only_when_asked(db_session, setup):
    _, calls = setup
    out = sa.analyze(db_session, USER, {"draft": "Ethics and Accountability", "parts": "answers"})
    assert out["answers"]["answers"] == [{"question": "What does progress need?"}]
    assert out["structure"] is None and out["own_links"] is None
    out = sa.analyze(db_session, USER, {"draft": "Ethics and Accountability", "parts": ["claims", "own_links"]})
    assert out["claims"]["claims"][0]["status"] == "unsourced" and out["own_links"] is not None
    assert calls["answers"] == 1 and calls["claims"] == 1


def test_one_paid_part_per_call(db_session, setup):
    _, calls = setup
    with pytest.raises(ValueError, match="one paid part"):
        sa.analyze(db_session, USER, {"draft": "Ethics and Accountability", "parts": "answers,claims"})
    assert calls["answers"] == 0 and calls["claims"] == 0


def test_a_user_who_cannot_pay_gets_a_sentence_not_a_failure(db_session, setup, monkeypatch):
    _, calls = setup
    monkeypatch.setattr(provider_keys, "can_pay", lambda *a, **k: False)
    out = sa.analyze(db_session, USER, {"draft": "Ethics and Accountability", "parts": "structure,answers"})
    assert out["structure"] is not None and out["answers"] is None
    assert out["refused"] == [{"part": "answers", "reason": "no OpenAI key to pay with: the user can add one in "
                                                            "Settings"}]
    assert calls["answers"] == 0


def test_unknown_parts_and_empty_input_are_refused(db_session, setup):
    with pytest.raises(ValueError, match="unknown part"):
        sa.analyze(db_session, USER, {"draft": "Ethics and Accountability", "parts": "readability"})
    with pytest.raises(ValueError, match="needs a saved draft"):
        sa.analyze(db_session, USER, {"text": "too short"})


def test_another_users_draft_is_not_found(db_session, setup):
    draft_id, _ = setup
    out = sa.analyze(db_session, uuid.uuid4(), {"draft": draft_id})
    assert out["found"] is False and out["structure"] is None


def test_nothing_is_stored(db_session, setup):
    draft_id, _ = setup
    sa.analyze(db_session, USER, {"draft": draft_id, "parts": "structure,own_links,answers"})
    assert db_session.query(SeoDraftAnalysis).filter(SeoDraftAnalysis.draft_id == draft_id).count() == 0
    assert db_session.get(SeoDraft, draft_id).content == TEXT


def test_the_tool_returns_its_declared_keys(db_session, setup, monkeypatch):
    from apps._shared.tool_results import TOOL_RESULTS
    from apps.search.agents import tools

    monkeypatch.setattr(tools, "_dispatch_tool_syscall",
                        lambda name, args, user_id, capability: sa.analyze(db_session, user_id, args))
    out = tools.seo_analyze({"draft": "Ethics and Accountability"}, str(USER), db_session)
    assert set(out) == set(TOOL_RESULTS["seo.analyze"]["properties"])
