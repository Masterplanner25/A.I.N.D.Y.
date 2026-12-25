"""A piece's themes come from what it says — WORK_MODEL_SPEC §11.2, decision 3 (owner, 2026-12-25).

The engines (influence graph, causal, narrative, strategy, playbook) reason from `core_themes`. They were the feed's
tags or title words, and on the owner's catalogue `ai` and `chatgpt` linked 67% of all pairs of pieces. The
load-bearing properties: themes come from the stored text against the author's other pieces; how the author writes
everywhere is not a theme, nor is a word said once, nor a term no other piece shares; the publisher's tags are kept
apart, never lost; a re-poll does not undo the text's themes; and a piece without text keeps ingest's.
"""
from __future__ import annotations

import os
import uuid
from collections import Counter
from datetime import datetime

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("DATABASE_URL", "sqlite:///:memory:")
os.environ.setdefault("AINDY_ALLOW_SQLITE", "1")

from AINDY.db.database import Base
from AINDY.db.models.user import User
from tests.helpers.app_profile import bootstrap_app_models
from tests.helpers.runtime import import_runtime_model_registry

pytestmark = pytest.mark.app_profile

#: Every piece ends like this, as the owner's do: how they write, not what one piece is about.
FOOTER = " Follow me on LinkedIn for more ChatGPT case study notes. Leave a comment below."
#: Topics, each written about in two pieces, so a theme can link them.
TOPICS = ["educational psychology", "infinite loop", "expert personas", "chain monitoring", "virality formula",
          "business growth", "memory recall"]


def _body(topic: str, other: str) -> str:
    return (f"This piece is about {topic}. The {topic} idea matters. Why {topic} works, at length. "
            f"In passing it mentions {other}. See https://dev.to/someone/a-post-123 and 2025 numbers. "
            "I don't think it's finished." + FOOTER)


@pytest.fixture()
def db():
    import_runtime_model_registry()
    bootstrap_app_models(required=True)
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False, bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


@pytest.fixture()
def owner(db):
    uid = uuid.uuid4()
    db.add(User(id=uid, email=f"{uid}@example.com", hashed_password="x", is_active=True))
    db.commit()
    return uid


def _piece(db, owner, n, *, text=None, core="ai,chatgpt", declared="ai,chatgpt", platform="DEV"):
    from apps.rippletrace.drop import DropPointDB

    from apps.rippletrace.services.content_ingest import drop_point_id_for

    url = f"https://dev.to/someone/part-{n}"
    row = DropPointDB(id=drop_point_id_for(str(owner), url), title=f"2025 ChatGPT Case Study Series: Part {n}", platform=platform,
                      url=url, date_dropped=datetime(2025, 3, 1), user_id=owner,
                      core_themes=core, declared_themes=declared, tagged_entities="", content_text=text)
    db.add(row)
    db.commit()
    return row


def _catalogue(db, owner):
    """Fourteen stored pieces, two per topic, and one with no text (a video)."""
    rows = []
    for i in range(14):
        topic = TOPICS[i // 2]
        rows.append(_piece(db, owner, i, text=_body(topic, TOPICS[(i // 2 + 3) % len(TOPICS)])))
    video = _piece(db, owner, 99, text=None, core="video,talk", declared=None, platform="YouTube")
    return rows, video


# ── the method ────────────────────────────────────────────────────────────────────────────


def test_links_numbers_and_contractions_are_not_terms_and_a_title_counts_three_times():
    from apps.rippletrace.services.piece_themes import terms

    counts = terms("Expert Personas", "Expert personas, see https://example.com/expert-x 2025. I don't know it's 3x.")
    assert counts["expert personas"] == 4 and counts["expert"] == 4  # three from the title, one from the text
    assert not any("http" in t or "example" in t or "don" in t or "2025" in t or "3x" in t for t in counts)


def test_a_phrase_does_not_cross_a_sentence():
    from apps.rippletrace.services.piece_themes import terms

    assert "growth memory" not in terms("", "Business growth. Memory recall.")


def test_the_authors_everywhere_words_a_once_said_word_and_a_one_piece_word_are_not_themes():
    from apps.rippletrace.services.piece_themes import pick

    piece = Counter({"chatgpt": 9, "loop": 5, "infinite loop": 5, "infinite": 5, "passing": 1, "zebra": 6})
    pieces_using = Counter({"chatgpt": 14, "loop": 2, "infinite loop": 2, "infinite": 2, "passing": 2, "zebra": 1})
    # chatgpt is in every piece, passing is said once, zebra is in this piece only; the phrase absorbs its words
    assert pick(piece, pieces_using, 14) == ["infinite loop"]


# ── over the catalogue ────────────────────────────────────────────────────────────────────


def test_themes_come_from_the_text_and_the_tags_are_kept_apart(db, owner):
    from apps.rippletrace.services.piece_themes import refresh_themes

    rows, video = _catalogue(db, owner)
    result = refresh_themes(db, owner)
    assert result == {"themed": 14, "changed": 14}
    first = rows[0]
    themes = first.core_themes.split(",")
    assert themes[0] == "educational psychology"
    assert not {"chatgpt", "case study", "linkedin", "comment"} & set(themes)
    assert (first.themes_source, first.declared_themes) == ("text", "ai,chatgpt")
    # the piece with no text keeps ingest's themes
    assert (video.core_themes, video.themes_source) == ("video,talk", None)


def test_two_pieces_on_one_topic_share_a_theme_and_others_do_not(db, owner):
    from apps.rippletrace.services.piece_themes import refresh_themes

    rows, _video = _catalogue(db, owner)
    refresh_themes(db, owner)
    a, b, c = (set(r.core_themes.split(",")) for r in (rows[0], rows[1], rows[2]))
    assert "educational psychology" in a & b
    assert not a & c


def test_too_few_pieces_keep_ingests_themes(db, owner):
    from apps.rippletrace.services.piece_themes import refresh_themes

    row = _piece(db, owner, 1, text=_body("infinite loop", "memory recall"))
    assert refresh_themes(db, owner)["changed"] == 0
    assert (row.core_themes, row.themes_source) == ("ai,chatgpt", None)


def test_due_until_refreshed_then_not_until_new_text(db, owner):
    from apps.rippletrace.services.piece_themes import refresh_if_due, themes_due

    _catalogue(db, owner)
    assert themes_due(db, owner) is True
    assert refresh_if_due(db, owner)["changed"] == 14
    assert themes_due(db, owner) is False
    assert refresh_if_due(db, owner) == {"themed": 0, "changed": 0}
    _piece(db, owner, 50, text=_body("virality formula", "business growth"))
    assert themes_due(db, owner) is True


# ── ingest keeps them ─────────────────────────────────────────────────────────────────────


def test_a_repoll_records_the_tags_as_declared_and_leaves_the_texts_themes(db, owner):
    from apps.rippletrace.services.content_ingest import upsert_drop_point
    from apps.rippletrace.services.piece_themes import refresh_themes

    rows, _video = _catalogue(db, owner)
    refresh_themes(db, owner)
    first = rows[0]
    before = first.core_themes
    row, created = upsert_drop_point(db, user_id=str(owner), url=first.url, title=first.title,
                                     summary="a summary", tags=["AI", "Education", " "])
    assert created is False and row.id == first.id
    assert row.core_themes == before
    assert row.declared_themes == "ai,education"


def test_a_new_piece_keeps_its_tags_as_declared_and_as_themes_until_its_text_is_read(db, owner):
    from apps.rippletrace.services.content_ingest import drop_point_to_dict, upsert_drop_point

    row, created = upsert_drop_point(db, user_id=str(owner), url="https://dev.to/someone/new-piece",
                                     title="A new piece", summary="", tags=["Agents", "AI"])
    assert created is True
    assert (row.core_themes, row.declared_themes, row.themes_source) == ("agents,ai", "agents,ai", None)
    shown = drop_point_to_dict(row)
    assert (shown["declared_themes"], shown["themes_from_text"]) == (["agents", "ai"], False)


def test_a_feed_without_tags_declares_nothing():
    from apps.rippletrace.services.content_ingest import declared_themes

    assert declared_themes([]) is None and declared_themes(None) is None and declared_themes([" "]) is None
