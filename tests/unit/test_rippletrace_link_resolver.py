"""A link to one of the owner's pieces counts even when it points at a copy RippleTrace never stored.

2026-12-20: the 2026 Agents series read as never linking itself (0 of 12) while 10 of its 12 pieces link the one
before: the footers link each earlier piece's LinkedIn article, and RippleTrace held one LinkedIn copy.
"""
from __future__ import annotations

import uuid
from datetime import datetime

import pytest

from apps.rippletrace.services.link_resolver import OwnPieceResolver

pytestmark = pytest.mark.app_profile

LI = "https://www.linkedin.com/pulse"
MED = "https://medium.com/masterplan-infinite-weave"


def _resolver(extra_copies=()):
    return OwnPieceResolver([
        ("chat", "2026 Agents Case Study Series: Chat Was Control",
         ["https://dev.to/masterplanner25/2026-agents-case-study-series-chat-was-control-1abc"]),
        ("coding", "2026 Agents Case Study Series: I Created a Coding Language",
         ["https://dev.to/masterplanner25/2026-agents-case-study-series-i-created-a-coding-language-2def",
          *extra_copies]),
        ("app", "2026 Agents Case Study Series: Wasn’t I Building An App?",
         [f"{MED}/2026-agents-case-study-series-some-other-slug-0f0f0f0f0f0f"]),
        ("why", "2025 ChatGPT/AI Duality of Progress Series: Why I Stopped Waiting",
         [f"{LI}/2025-chatgptai-duality-progress-series-why-i-stopped-waiting-knight-zb06c"]),
    ])


def test_a_stored_copy_resolves_exactly():
    assert _resolver().resolve("https://dev.to/masterplanner25/2026-agents-case-study-series-chat-was-control-1abc") == "chat"


def test_a_linkedin_article_never_stored_resolves_by_its_slug():
    """The place (www.linkedin.com/pulse) is learned from the one LinkedIn copy that is stored; LinkedIn's slug
    drops small words and adds the author and an id."""
    r = _resolver()
    assert r.resolve(f"{LI}/2026-agents-case-study-series-chat-control-shawn-knight-iaocc/") == "chat"
    assert r.resolve(f"{LI}/2026-agents-case-study-series-i-created-coding-language-shawn-knight-t6ahc") == "coding"


def test_a_medium_copy_never_stored_resolves_and_apostrophes_fold():
    assert _resolver().resolve(f"{MED}/2026-agents-case-study-series-wasnt-i-building-an-app-8a442a4f3116") == "app"


def test_a_slug_somewhere_the_owner_does_not_publish_stays_external():
    assert _resolver().resolve("https://someone-else.blog/2026-agents-case-study-series-chat-was-control") is None


def test_a_place_with_no_stored_copy_is_not_learned():
    r = OwnPieceResolver([("chat", "2026 Agents Case Study Series: Chat Was Control",
                           ["https://dev.to/masterplanner25/chat"])])
    assert r.resolve(f"{LI}/2026-agents-case-study-series-chat-control-shawn-knight-iaocc") is None


def test_a_slug_that_fits_two_titles_about_equally_resolves_to_neither():
    r = OwnPieceResolver([
        ("a", "Series Notes Part Alpha", [f"{MED}/x-1"]),
        ("b", "Series Notes Part Beta", [f"{MED}/x-2"]),
    ])
    assert r.resolve(f"{MED}/series-notes-part-0a0a0a0a") is None


def test_a_thin_slug_names_nothing():
    assert _resolver().resolve(f"{LI}/chat") is None


# ── through the planner's summary and the per-piece report ─────────────────────────────


@pytest.fixture()
def series(db_session):
    from apps.rippletrace.container import ContainerDB
    from apps.rippletrace.models import DropPointDB

    owner = uuid.uuid4()
    db_session.add(ContainerDB(user_id=owner, name="Agents Series", normalized="agents series", status="confirmed"))

    def piece(slug, title, when, links, url, series="Agents Series"):
        row = DropPointDB(id=f"dp-{slug}-{uuid.uuid4().hex[:6]}", title=title, platform="DEV", url=url,
                          date_dropped=when, user_id=owner, core_themes="", tagged_entities=series,
                          intent="published", content_links=links)
        db_session.add(row)
        return row

    # One LinkedIn article stored, so the place is known; the series' own LinkedIn copies are not stored.
    piece("li", "An Older Piece On Something Else", datetime(2026, 8, 1), [],
          f"{LI}/an-older-piece-on-something-else-knight-ab12c", series="")
    one = piece("one", "Agents Series: Chat Was Control", datetime(2026, 9, 1), [],
                "https://dev.to/masterplanner25/agents-series-chat-was-control-1abc")
    two = piece("two", "Agents Series: The Runner Learned to Wait", datetime(2026, 9, 8),
                [f"{LI}/agents-series-chat-control-shawn-knight-iaocc"],  # the footer: back, through LinkedIn
                "https://dev.to/masterplanner25/agents-series-the-runner-learned-to-wait-2def")
    db_session.commit()
    return {"owner": owner, "one": one, "two": two}


def test_the_planner_summary_counts_a_link_back_through_linkedin(db_session, series):
    from apps.rippletrace.services.agent_context import planning_summary

    summary = planning_summary(user_id=series["owner"], db=db_session)
    [entry] = summary["series"]
    assert entry["links_previous"] == 1 and entry["next_not_linked"] == 1
    assert "Agents Series: Chat Was Control" not in summary["orphan_titles"]  # linked, through LinkedIn
    assert "Agents Series 1 / 0 of 1" in summary["block"]


def test_the_piece_report_counts_it_too(db_session, series):
    from apps.rippletrace.services.piece_links import piece_link_report

    report = piece_link_report(db_session, series["owner"], series["two"].id)
    assert [p["title"] for p in report["links_to"]] == ["Agents Series: Chat Was Control"]
    assert report["other_links"] == 0
