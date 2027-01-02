"""WORLDVIEW_AND_KNOWLEDGE_SPEC phase B: positions proposed from the person's published writing.

The model call is replaced; what is tested is what the reader does with an answer: a quote must be in the piece, a
denied position is never proposed again, a restated one gains evidence instead of a second proposal, each piece is
read once, and the job reads nothing until the backfill is approved.
"""
from __future__ import annotations

import json
import uuid
from datetime import date

import pytest

from apps.masterplan.services import worldview as wv
from apps.masterplan.services import worldview_reader as reader
from apps.masterplan.worldview import Position, PositionEvidence, WorldviewRead

pytestmark = pytest.mark.app_profile


@pytest.fixture
def owner():
    return str(uuid.uuid4())


def _piece(key, published, *passages, title=None):
    return {"key": key, "title": title or f"Piece {key}", "url": f"https://example.com/{key}",
            "published": published, "passages": [(i, f"node-{key}-{i}", t) for i, t in enumerate(passages, 1)],
            "text": "\n\n".join(passages)}


def _answer(monkeypatch, *positions, calls=None):
    def fake(messages, *, user_id, db=None):
        if calls is not None:
            calls.append(messages)
        body = {"positions": [{"statement": p[0], "quote": p[1], "same_as": p[2] if len(p) > 2 else None}
                              for p in positions]}
        return json.dumps(body), {"model": "test-model", "input_tokens": 1200, "output_tokens": 80}
    monkeypatch.setattr(reader, "_complete", fake)


FIRST = _piece("a", date(2026, 2, 1), "Most tools ship features. But capability is not a product: a product is "
                                      "what someone can rely on, on a Tuesday, without you.")
LATER = _piece("b", date(2026, 8, 1), "I said it in February and I will say it again: capability is not a product.")


def test_pieces_are_grouped_ordered_and_only_the_persons(monkeypatch, db_session, owner):
    other = str(uuid.uuid4())

    def node(user, drop, chunk, text, published):
        return {"id": f"{drop}-{chunk}", "user_id": user, "source": "published_work",
                "content": f"Title (dev, {published}; part {chunk} of 2)\n\n{text}",
                "extra": {"drop_point_id": drop, "title": f"T{drop}", "url": f"u{drop}", "published": published,
                          "chunk": chunk}}

    nodes = [node(owner, "late", 2, "second half", "2026-05-01"), node(owner, "late", 1, "first half", "2026-05-01"),
             node(owner, "early", 1, "early piece", "2026-01-01"), node(other, "theirs", 1, "not yours", "2025-01-01")]

    class FakeDAO:
        def __init__(self, db):
            pass

        def get_by_tags(self, tags, limit, user_id):
            assert tags == ["published_work"]
            return nodes

    monkeypatch.setattr("AINDY.db.dao.memory_node_dao.MemoryNodeDAO", FakeDAO)
    found = reader.pieces(db_session, owner)
    assert [p["key"] for p in found] == ["early", "late"]
    assert found[1]["text"] == "first half\n\nsecond half"
    assert found[1]["published"] == date(2026, 5, 1)


def test_a_position_with_its_quote_is_proposed_and_the_read_recorded(monkeypatch, db_session, owner):
    _answer(monkeypatch, ("Capability is not a product.", "capability is not a product: a product is what someone "
                                                          "can rely on"))
    result = reader.read_piece(db_session, owner, FIRST)
    assert result["kept"] == 1 and result["found"] == 1
    proposed = wv.overview(db_session, owner)["proposed"]
    assert [p["statement"] for p in proposed] == ["Capability is not a product."]
    assert proposed[0]["first_stated"] == "2026-02-01" and proposed[0]["source"] == "writing"
    assert proposed[0]["evidence"][0]["piece_url"] == "https://example.com/a"
    read = db_session.query(WorldviewRead).filter(WorldviewRead.user_id == uuid.UUID(owner)).one()
    assert (read.piece_key, read.found, read.kept, read.model, read.input_tokens) == ("a", 1, 1, "test-model", 1200)
    assert wv.overview(db_session, owner)["pieces_read"] == 1


def test_a_quote_not_in_the_piece_drops_the_position(monkeypatch, db_session, owner):
    _answer(monkeypatch, ("Capability is not a product.", "Capabilities are never products, whatever they say."),
            ("Reliability is what people buy.", "x"))
    assert reader.read_piece(db_session, owner, FIRST)["kept"] == 0
    assert db_session.query(Position).filter(Position.user_id == uuid.UUID(owner)).count() == 0


def test_a_quote_matches_across_spacing_and_typographic_quotes(db_session):
    piece = _piece("q", None, "He said “ship it”   and\nwe   shipped the thing that day.")
    assert reader.find_quote(piece, 'He said "ship it" and we shipped the thing') == "node-q-1"
    assert reader.find_quote(piece, "short") is None


def test_a_restated_position_gains_evidence_not_a_second_proposal(monkeypatch, db_session, owner):
    _answer(monkeypatch, ("Capability is not a product.", "capability is not a product: a product"))
    reader.read_piece(db_session, owner, FIRST)
    pid = wv.overview(db_session, owner)["proposed"][0]["id"]
    wv.decide(db_session, owner, pid, "held")
    _answer(monkeypatch, ("Capabilities are not products.", "capability is not a product."))
    assert reader.read_piece(db_session, owner, LATER)["kept"] == 1
    overview = wv.overview(db_session, owner)
    assert overview["proposed"] == [] and len(overview["held"]) == 1
    held = overview["held"][0]
    assert (held["first_stated"], held["last_developed"], held["pieces"]) == ("2026-02-01", "2026-08-01", 2)


def test_the_model_can_name_a_known_position_said_in_other_words(monkeypatch, db_session, owner):
    _answer(monkeypatch, ("Capability is not a product.", "capability is not a product: a product"))
    reader.read_piece(db_session, owner, FIRST)
    calls = []
    _answer(monkeypatch, ("Shipping a skill is different from shipping something people rely on.",
                          "I said it in February and I will say it again", "K1"), calls=calls)
    assert reader.read_piece(db_session, owner, LATER)["kept"] == 1
    assert "K1: Capability is not a product." in calls[0][1]["content"]
    proposed = wv.overview(db_session, owner)["proposed"]
    assert len(proposed) == 1 and proposed[0]["pieces"] == 2 and proposed[0]["last_developed"] == "2026-08-01"


def test_a_same_as_out_of_range_falls_back_to_a_new_proposal(monkeypatch, db_session, owner):
    _answer(monkeypatch, ("Capability is not a product.", "capability is not a product: a product", "K9"))
    assert reader.read_piece(db_session, owner, FIRST)["kept"] == 1
    assert len(wv.overview(db_session, owner)["proposed"]) == 1


def test_at_most_two_a_piece():
    many = {"positions": [{"statement": f"Claim number {i} holds.", "quote": "q"} for i in range(5)]}
    assert len(reader._parse(json.dumps(many))) == 2


def test_a_denied_position_is_never_proposed_again(monkeypatch, db_session, owner):
    _answer(monkeypatch, ("Capability is not a product.", "capability is not a product: a product"))
    reader.read_piece(db_session, owner, FIRST)
    wv.decide(db_session, owner, wv.overview(db_session, owner)["proposed"][0]["id"], "denied")
    calls = []
    _answer(monkeypatch, ("Capabilities are not products.", "capability is not a product."), calls=calls)
    assert reader.read_piece(db_session, owner, LATER)["kept"] == 0
    assert "Capability is not a product." in calls[0][1]["content"].split("KNOWN")[1]  # shown under REJECTED
    assert wv.overview(db_session, owner)["proposed"] == []


def test_each_piece_is_read_once(monkeypatch, db_session, owner):
    monkeypatch.setattr(reader, "pieces", lambda db, user_id: [FIRST, LATER])
    _answer(monkeypatch)
    assert [r["piece"] for r in reader.read_unread(db_session, owner, 1)] == ["Piece a"]
    assert [p["key"] for p in reader.unread(db_session, owner)] == ["b"]
    assert [r["piece"] for r in reader.read_unread(db_session, owner, 10)] == ["Piece b"]
    assert reader.unread(db_session, owner) == []


def test_a_key_problem_stops_the_run_and_leaves_the_piece_unread(monkeypatch, db_session, owner):
    from apps._shared.provider_keys import ProviderKeyProblem

    monkeypatch.setattr(reader, "pieces", lambda db, user_id: [FIRST])

    def no_key(messages, *, user_id, db=None):
        raise ProviderKeyProblem("openai", "missing", "")
    monkeypatch.setattr(reader, "_complete", no_key)
    with pytest.raises(ProviderKeyProblem):
        reader.read_unread(db_session, owner, 5)
    assert [p["key"] for p in reader.unread(db_session, owner)] == ["a"]


def test_an_unparseable_answer_proposes_nothing():
    assert reader._parse("not json") == []
    assert reader._parse('{"positions": [{"statement": 3}, "x", {"statement": "A b c.", "quote": "q"}]}') == [
        {"statement": "A b c.", "quote": "q", "same_as": None}]


def test_the_job_reads_nothing_until_the_backfill_is_approved(monkeypatch):
    monkeypatch.delenv("AINDY_ENVIRONMENT", raising=False)
    monkeypatch.delenv("AINDY_WORLDVIEW_READ_PER_TICK", raising=False)
    assert reader.worldview_read_tick()["skipped"] is True
    monkeypatch.setenv("AINDY_WORLDVIEW_READ_PER_TICK", "nonsense")
    assert reader.per_tick() == 0
    monkeypatch.setenv("AINDY_WORLDVIEW_READ_PER_TICK", "5")
    assert reader.per_tick() == 5


def test_held_positions_are_always_among_the_known(monkeypatch, db_session, owner):
    """Newest-first, the oldest held positions fell off the list the model is shown and gained nothing more."""
    wv.state(db_session, owner, "Capability is not a product")
    for i, word in enumerate(("apples", "bridges", "candles")):
        db_session.add(Position(user_id=uuid.UUID(owner), statement=f"Newer claim about {word}", status="proposed",
                                position_key=wv.position_key(f"Newer claim about {word}"), source="writing"))
    db_session.commit()
    monkeypatch.setattr(reader, "MAX_KNOWN", 2)
    known, _rejected = reader._known(db_session, owner)
    assert known[0] == "Capability is not a product" and len(known) == 2


def test_evidence_is_not_added_twice_for_the_same_passage(monkeypatch, db_session, owner):
    _answer(monkeypatch, ("Capability is not a product.", "capability is not a product: a product"))
    reader.read_piece(db_session, owner, FIRST)
    db_session.query(WorldviewRead).delete()
    db_session.commit()
    reader.read_piece(db_session, owner, FIRST)
    assert db_session.query(PositionEvidence).count() == 1


def test_the_reader_is_told_to_keep_a_position_whole_and_may_quote_both_sides(db_session, owner):
    """2027-01-02: "An agent can create enormous progress without you" was proposed without the limit its next line sets."""
    system = reader._messages(FIRST, [], [])[0]["content"]
    assert "State the WHOLE position" in system and "follow one another" in system
    piece = _piece("w", None, "Both sides:\n\nAn agent can do a lot alone.\n\nand:\n\nCapability can outrun understanding.")
    assert reader.find_quote(piece, "An agent can do a lot alone.\n\nand:\n\nCapability can outrun understanding.") == "node-w-1"
