"""Worldview: the positions the person holds (WORLDVIEW_AND_KNOWLEDGE_SPEC, phase A; decisions taken 2026-12-23).

A position is one sentence the person holds. It is proposed from their published writing (phase B) or stated by them,
and only the person decides it: `held`, `denied` or `skipped`. A held position can be `abandoned` and is kept, never
deleted: how someone changed their mind is information. A denied position is never proposed or used again; the
claims' similarity, over word stems, recognises it reworded.

Feeds the loop, never the score: `tests/unit/test_worldview_positions.py` holds the modules allowed to read it.
"""
from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any

from apps.masterplan.services.resolution_review import _similar, _tokens, claim_key
from apps.masterplan.worldview import Position, PositionChallenge, PositionEvidence, WorldviewRead

DECISIONS = ("held", "denied", "skipped")
CHALLENGE_DECISIONS = ("changed", "both", "earlier")
MAX_STATEMENT = 300


_SUFFIXES = ("ingly", "edly", "ing", "ly", "ed", "es", "s")


def _stem(word: str) -> str:
    """A word's plain form, crudely: enough that "working remotely" and "remote work" share their words. Applied to
    both sides, so it only has to be consistent, not correct (the first live check missed exactly that rewording)."""
    for suffix in _SUFFIXES:
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            word = word[: -len(suffix)]
            break
    return word[:-1] if word.endswith("e") and len(word) > 4 else word


def _words(statement: str) -> set[str]:
    return {_stem(w) for w in _tokens(statement)}


def _same_position(a: str, b: str) -> bool:
    return _similar(_words(a), _words(b))


def _uid(user_id: Any) -> uuid.UUID:
    return uuid.UUID(str(user_id))


def position_key(statement: str) -> str:
    return claim_key(statement)


def _clean(statement: Any) -> str:
    text = " ".join(str(statement or "").split())
    if not text:
        raise ValueError("a position needs a statement")
    if len(text) > MAX_STATEMENT:
        raise ValueError(f"a position is one sentence: {MAX_STATEMENT} characters at most")
    if not position_key(text):
        raise ValueError("a position needs words to recognise it by")
    return text


def _owned(db, user_id: Any, position_id: Any) -> Position:
    try:
        pid = uuid.UUID(str(position_id))
    except ValueError:
        raise LookupError(position_id) from None
    row = db.query(Position).filter(Position.id == pid, Position.user_id == _uid(user_id)).first()
    if row is None:
        raise LookupError(position_id)
    return row


#: How much of the piece is shown on each side of a quote.
CONTEXT_CHARS = 280


def _around(content: str, quote: str, chars: int = CONTEXT_CHARS) -> str | None:
    """The quote with what the piece says just before and after it, so a line lifted out of its point can be seen for
    what it is. None when the quote is not found, or nothing surrounds it."""
    _head, sep, body = (content or "").partition("\n\n")  # the archive's header line ("Title (platform, date; ...)")
    body = body if sep else content or ""
    words = quote.split()
    if not words:
        return None
    loose = (re.sub("['‘’]", "['‘’]", re.sub('["“”]', '["“”]', re.sub("[-—–]", "[-—–]", re.escape(w).replace("\\-", "-"))))
             for w in words)
    hit = re.search(r"\s+".join(loose), body, re.IGNORECASE)
    if hit is None:
        return None
    start, end = max(0, hit.start() - chars), min(len(body), hit.end() + chars)
    before, after = body[start:hit.start()], body[hit.end():end]
    if start:  # cut at a word, not inside one
        before = "…" + before.partition(" ")[2]
    if end < len(body):
        after = after.rpartition(" ")[0] + "…"
    if not before.strip() and not after.strip():
        return None
    return " ".join(f"{before}{hit.group(0)}{after}".split())


def _with_context(db, user_id: Any, views: list[dict[str, Any]], chars: int = CONTEXT_CHARS) -> None:
    """Adds `context` to the evidence of the positions the person is asked about."""
    from AINDY.memory.memory_persistence import MemoryNodeModel

    items = [e for v in views for e in v["evidence"]]
    ids = set()
    for item in items:
        try:
            ids.add(uuid.UUID(str(item["memory_node_id"])))
        except ValueError:
            continue
    content = {}
    if ids:
        content = {str(nid): text for nid, text in
                   db.query(MemoryNodeModel.id, MemoryNodeModel.content)
                   .filter(MemoryNodeModel.id.in_(ids), MemoryNodeModel.user_id == _uid(user_id)).all()}
    for item in items:
        item["context"] = _around(content.get(str(item["memory_node_id"]), ""), item["quote"], chars)


def _view(db, row: Position) -> dict[str, Any]:
    evidence = (db.query(PositionEvidence).filter(PositionEvidence.position_id == row.id)
                .order_by(PositionEvidence.published_on.asc().nullslast()).all())
    return {
        "id": str(row.id),
        "statement": row.statement,
        "status": row.status,
        "source": row.source,
        "first_stated": row.first_stated.isoformat() if row.first_stated else None,
        "last_developed": row.last_developed.isoformat() if row.last_developed else None,
        "pieces": len({e.piece_url or e.memory_node_id for e in evidence}),
        "evidence": [{"quote": e.quote, "piece_title": e.piece_title, "piece_url": e.piece_url,
                      "memory_node_id": e.memory_node_id,
                      "published_on": e.published_on.isoformat() if e.published_on else None} for e in evidence],
        "decided_at": row.decided_at.isoformat() if row.decided_at else None,
    }


def _challenges(db, user_id: Any, by_id: dict[uuid.UUID, Position]) -> tuple[list[dict[str, Any]], dict, set]:
    """The questions to ask now, what replaced each abandoned position, and the proposals those questions cover.

    A question is asked only while the earlier position is held and the later one is held or still proposed: one the
    person skipped or denied challenges nothing. One whose earlier position is only proposed waits until it is held."""
    rows = (db.query(PositionChallenge).filter(PositionChallenge.user_id == _uid(user_id))
            .order_by(PositionChallenge.created_at.desc()).all())
    asked, replaced, covered = [], {}, set()
    for row in rows:
        earlier, later = by_id.get(row.earlier_id), by_id.get(row.later_id)
        if earlier is None or later is None:
            continue
        if row.status == "changed":
            replaced.setdefault(earlier.id, later.statement)
        elif row.status == "open" and earlier.status == "held" and later.status in ("held", "proposed"):
            asked.append({"id": str(row.id), "why": row.why, "earlier": _view(db, earlier), "later": _view(db, later)})
            covered.add(later.id)
    return asked, replaced, covered


def overview(db, user_id: Any) -> dict[str, Any]:
    """Questions where later writing pushes against a held position, proposals waiting for the person, held positions,
    abandoned ones; and how many were denied or skipped. A proposal a question covers is asked there, not twice."""
    rows = (db.query(Position).filter(Position.user_id == _uid(user_id))
            .order_by(Position.created_at.desc()).all())
    by = {s: [r for r in rows if r.status == s] for s in ("proposed", "held", "abandoned", "denied", "skipped")}
    challenges, replaced, covered = _challenges(db, user_id, {r.id: r for r in rows})
    proposed = [_view(db, r) for r in by["proposed"] if r.id not in covered]
    _with_context(db, user_id, proposed + [c[side] for c in challenges for side in ("earlier", "later")])
    return {
        "challenges": challenges,
        "proposed": proposed,
        "held": [_view(db, r) for r in by["held"]],
        "abandoned": [{**_view(db, r), "replaced_by": replaced.get(r.id)} for r in by["abandoned"]],
        "denied_count": len(by["denied"]),
        "skipped_count": len(by["skipped"]),
        "pieces_read": db.query(WorldviewRead).filter(WorldviewRead.user_id == _uid(user_id)).count(),
    }


def state(db, user_id: Any, statement: Any) -> dict[str, Any]:
    """The person states a position: it is held at once. Their word outranks any earlier decision on the same
    position, so a denied or abandoned one with the same key becomes held again."""
    text = _clean(statement)
    key = position_key(text)
    row = (db.query(Position).filter(Position.user_id == _uid(user_id), Position.position_key == key).first())
    if row is None:
        # The same position reworded: a denial of it would otherwise outlive the person's own word.
        earlier = db.query(Position).filter(Position.user_id == _uid(user_id),
                                            Position.status.in_(("denied", "abandoned", "skipped"))).all()
        row = next((r for r in earlier if _same_position(text, r.statement)), None)
        if row is not None:
            row.position_key = key
    now = datetime.now(timezone.utc)
    if row is None:
        row = Position(user_id=_uid(user_id), statement=text, position_key=key, status="held", source="stated",
                       first_stated=now.date(), last_developed=now.date(), decided_at=now)
        db.add(row)
    else:
        row.statement = text
        row.status = "held"
        row.decided_at = now
    db.commit()
    return _view(db, row)


def decide(db, user_id: Any, position_id: Any, decision: Any) -> dict[str, Any]:
    """The person's decision on a proposal: held, denied or skipped. Only a proposal is decided."""
    choice = str(decision or "").strip().lower()
    if choice not in DECISIONS:
        raise ValueError(f"decision must be one of: {', '.join(DECISIONS)}")
    row = _owned(db, user_id, position_id)
    if row.status != "proposed":
        raise ValueError(f"this position is {row.status}, not waiting for a decision")
    row.status = choice
    row.decided_at = datetime.now(timezone.utc)
    db.commit()
    return _view(db, row)


def _reword(db, user_id: Any, row: Position, statement: Any, answered: uuid.UUID | None = None) -> None:
    """Puts the position in the person's own words, keeping its evidence and dates. It is then compared afresh, and the
    questions about the old words that wait, or were found not worth asking, are dropped (not `answered`, the one being decided). Does not commit."""
    text = _clean(statement)
    key = position_key(text)
    twin = (db.query(Position).filter(Position.user_id == _uid(user_id), Position.position_key == key,
                                      Position.id != row.id).first())
    if twin is not None:
        raise ValueError(f"you already have that position ({twin.status})")
    if text == row.statement:
        return
    row.statement, row.position_key, row.challenges_checked_at = text, key, None
    open_ones = (db.query(PositionChallenge)
                 .filter(PositionChallenge.status.in_(("open", "unrelated")),
                         (PositionChallenge.earlier_id == row.id) | (PositionChallenge.later_id == row.id)).all())
    for question in open_ones:
        if question.id == answered:
            continue
        later = db.query(Position).filter(Position.id == question.later_id).first()
        if later is not None:
            later.challenges_checked_at = None  # asked again if the new words still leave a question
        db.delete(question)


def reword(db, user_id: Any, position_id: Any, statement: Any) -> dict[str, Any]:
    """The person says it in their own words, and so holds it: a proposal the reader worded badly or cut short, or a
    held position they want to state better."""
    row = _owned(db, user_id, position_id)
    if row.status not in ("proposed", "held"):
        raise ValueError(f"only a proposed or held position can be reworded; this one is {row.status}")
    _reword(db, user_id, row, statement)
    row.status = "held"
    row.decided_at = datetime.now(timezone.utc)
    db.commit()
    return _view(db, row)


def abandon(db, user_id: Any, position_id: Any) -> dict[str, Any]:
    """The person no longer holds it. Kept, never deleted (§4.2)."""
    row = _owned(db, user_id, position_id)
    if row.status != "held":
        raise ValueError(f"only a held position can be abandoned; this one is {row.status}")
    row.status = "abandoned"
    row.decided_at = datetime.now(timezone.utc)
    db.commit()
    return _view(db, row)


def hold_again(db, user_id: Any, position_id: Any) -> dict[str, Any]:
    """An abandoned position the person holds again."""
    row = _owned(db, user_id, position_id)
    if row.status != "abandoned":
        raise ValueError(f"only an abandoned position can be held again; this one is {row.status}")
    row.status = "held"
    row.decided_at = datetime.now(timezone.utc)
    db.commit()
    return _view(db, row)


def decide_challenge(db, user_id: Any, challenge_id: Any, decision: Any, statement: Any = None) -> dict[str, Any]:
    """The person's answer where later writing pushes against a position they hold (§4.2, phase D):

    - `changed`: they changed their mind. The earlier one is abandoned (kept), the later one held.
    - `both`: they hold both.
    - `earlier`: they still hold the earlier one. A later one that was only proposed is skipped, not denied: they did
      write it.

    With a `statement`, the later one is held in those words instead of the ones it was read as."""
    choice = str(decision or "").strip().lower()
    if choice not in CHALLENGE_DECISIONS:
        raise ValueError(f"decision must be one of: {', '.join(CHALLENGE_DECISIONS)}")
    if statement is not None and choice == "earlier":
        raise ValueError("the later position is not held, so it is not reworded")
    try:
        cid = uuid.UUID(str(challenge_id))
    except ValueError:
        raise LookupError(challenge_id) from None
    row = (db.query(PositionChallenge)
           .filter(PositionChallenge.id == cid, PositionChallenge.user_id == _uid(user_id)).first())
    if row is None:
        raise LookupError(challenge_id)
    earlier, later = _owned(db, user_id, row.earlier_id), _owned(db, user_id, row.later_id)
    if row.status != "open" or earlier.status != "held" or later.status not in ("held", "proposed"):
        raise ValueError("this question is no longer open")
    if statement is not None:
        _reword(db, user_id, later, statement, answered=row.id)
    now = datetime.now(timezone.utc)
    if later.status == "proposed":
        later.status = "skipped" if choice == "earlier" else "held"
        later.decided_at = now
    if choice == "changed":
        earlier.status = "abandoned"
        earlier.decided_at = now
    row.status = choice
    row.decided_at = now
    db.commit()
    return {"id": str(row.id), "decision": choice, "earlier": _view(db, earlier), "later": _view(db, later)}


def is_refused(db, user_id: Any, statement: str) -> bool:
    """Phase B's guard: a statement the person denied is never proposed again, reworded or not (the claims'
    similarity: enough shared words, or the shorter almost wholly inside the longer)."""
    denied = db.query(Position.statement).filter(Position.user_id == _uid(user_id), Position.status == "denied").all()
    return any(_same_position(statement, text) for (text,) in denied)


# ── Phase C: what reads held positions (decision 4; the drafter, §4.4). Never the score (decision 5). ─────────────

#: The planner's block, at most: the domain-block backstop is 1,600 characters (`runtime_extensions`).
PLANNER_POSITIONS = 15
PLANNER_BLOCK_CAP = 1_400
DRAFTER_POSITIONS = 40


def _statements(db, user_id: Any, status: str, limit: int) -> list[Position]:
    from sqlalchemy import func

    return (db.query(Position).filter(Position.user_id == _uid(user_id), Position.status == status)
            .order_by(func.coalesce(Position.last_developed, func.date(Position.decided_at)).desc().nullslast(),
                      Position.created_at.desc())
            .limit(limit).all())


def planner_context(db, user_id: Any) -> dict[str, Any]:
    """The planner's "the user holds" block (decision 4): held positions only, most recently developed first, capped.

    All of them while they are few. The planner-context hook is not given the run's objective, so "the ones most
    related to the objective" (§4.4) waits for that; the cap keeps the block bounded meanwhile."""
    rows = _statements(db, user_id, "held", PLANNER_POSITIONS + 1)
    if not rows:
        return {"block": ""}
    head = ("POSITIONS THE USER HOLDS (confirmed by them): plan in line with these, and never propose work that "
            "argues against one.")
    lines = [head]
    for row in rows[:PLANNER_POSITIONS]:
        line = f"- {' '.join(row.statement.split())}"
        if sum(len(x) + 1 for x in lines) + len(line) > PLANNER_BLOCK_CAP:
            break
        lines.append(line)
    shown = len(lines) - 1
    if len(rows) > shown:
        lines.append("- (and more, not listed)")
    return {"block": "\n".join(lines)}


def drafter_lists(db, user_id: Any) -> str:
    """For `content.draft` (§4.4): the held positions, which a draft may argue, and the denied ones, which it never
    may. Empty when the person has decided none."""
    held = _statements(db, user_id, "held", DRAFTER_POSITIONS)
    denied = _statements(db, user_id, "denied", DRAFTER_POSITIONS)
    parts = []
    if held:
        parts.append("POSITIONS THE PERSON HOLDS (confirmed by them)\n"
                     + "\n".join(f"- {' '.join(r.statement.split())}" for r in held))
    if denied:
        parts.append("POSITIONS THE PERSON REJECTED (never argue or assert these)\n"
                     + "\n".join(f"- {' '.join(r.statement.split())}" for r in denied))
    return "\n\n".join(parts)

