"""Positions proposed from the person's published writing (WORLDVIEW_AND_KNOWLEDGE_SPEC phase B).

The archive (`content_archive`, WORK_MODEL_SPEC §5) keeps each published piece as memory passages, source
`published_work`, each carrying its piece's id, title, url and date. This reads one piece at a time, asks a model for
the positions the piece argues, each with a quote from it, and proposes them for the person to decide.

- **A quote must be in the piece**, word for word (spacing aside), or the position is dropped: the evidence is the
  provenance, and a paraphrase cannot be opened and checked.
- **A denied position is never proposed again**, reworded or not (`worldview.is_refused`).
- **The same position from another piece adds evidence** to the one already there (held, proposed, abandoned or
  skipped), moving `first_stated` / `last_developed`; it is not proposed twice.
- **Each piece is read once** (`worldview_reads`), which also records what the call spent.
- **The person's key pays** (FR-59, `llm_client`); the scheduled job asks `can_pay` first and is outward, so the
  laptop's dev stack never runs it. It reads `AINDY_WORLDVIEW_READ_PER_TICK` pieces a tick, 0 by default: the backfill
  waits until the owner has judged the first ten (spec §5, phase B).
"""
from __future__ import annotations

import json
import logging
import os
import re
import threading
from datetime import date, datetime, timezone
from typing import Any

from apps._shared.environment import outward_job
from apps.masterplan.services import worldview
from apps.masterplan.worldview import Position, PositionEvidence, WorldviewRead

logger = logging.getLogger(__name__)

#: The extraction model. gpt-5.5 like the drafter: the older models skipped instructions (masterplan/CLAUDE.md).
DEFAULT_MODEL = "gpt-5.5"
#: Two, not five: the first sample (2026-12-24, ten pieces) gave 35 proposals at five a piece, many of them one
#: piece's slogans, which would have meant ~600 for the owner to decide across the catalogue.
MAX_POSITIONS_PER_PIECE = 2
MAX_QUOTE = 300
#: A piece's text sent to the model, at most (the archive measured 5-11k characters a piece).
MAX_PIECE_CHARS = 24_000
#: How many existing statements the model is shown, numbered, so it can say a position is one of them. Held ones come
#: first: at 150 newest-first, the 183 of 2027-01-01 had pushed the oldest held positions out, so they gained nothing.
MAX_KNOWN = 300
SOURCE = "published_work"

_tick_lock = threading.Lock()

_SYSTEM = """You read one piece of the author's published writing and list the POSITIONS the author holds and argues
in it.

A position is a claim the author believes and defends, in one sentence, in the author's own terms: "Capability is not
a product", "A plan nobody can execute is a wish". It is NOT:
- a fact, an event or an announcement ("I released version 2"),
- a description of a product, project or how something works,
- a view the author reports, quotes or argues against,
- advice so generic anyone would agree ("Hard work matters").

- a line that only restates this piece's headline or its one example ("AI proves better automation means higher
  efficiency"): a position is something the author would still defend in other pieces.

State the WHOLE position: if the author limits it, sets a condition on it or pairs it with its other side, that belongs
in the sentence. Where a piece sets two lines against each other to make one point ("Remote work gives you your time
back." and, next, "Without boundaries, it takes all of it."), that is ONE position ("Remote work gives you your time
back only if you set boundaries"), never one for each half. Read what comes before and after a line before you lift
it: would the author object that it leaves out the point?

It must also make sense to someone who has not read the piece. If its subject is only clear from the piece, or the line is
a figure of speech, NAME the subject in the author's terms: in a piece on hiring, "Stop looking for unicorns" is "When
hiring, stop looking for unicorns".

Return at most {max_positions}: the piece's central positions, not every line that could be one; none is a fine answer.
For each, give a QUOTE:
a passage copied word for word from the piece, at most {max_quote} characters, that states or argues the position.
Copy it exactly; do not paraphrase or add ellipses. It may run over several sentences that follow one another, and should
when the position has two sides, but never join sentences that are apart.

If a position MEANS the same as one of the KNOWN statements below, even in different words ("AI won't replace you,
but someone using AI will" and "AI isn't replacing people, it's multiplying them"), set "same_as" to its number
("K3") and return that statement as written; otherwise "same_as" is null. Never return one of the REJECTED
statements, or anything that means the same.

Answer with JSON only: {{"positions": [{{"statement": "...", "quote": "...", "same_as": "K3" or null}}]}}"""


def _model() -> str:
    return (os.getenv("AINDY_WORLDVIEW_MODEL") or "").strip() or DEFAULT_MODEL


def per_tick() -> int:
    try:
        return max(0, int((os.getenv("AINDY_WORLDVIEW_READ_PER_TICK") or "0").strip()))
    except ValueError:
        return 0


# ── The pieces ─────────────────────────────────────────────────────────────────────────────

def _date(value: Any) -> date | None:
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        return None


def _body(content: str) -> str:
    """A passage's text without the archive's header line ("Title (platform, date; part i of n)")."""
    head, sep, rest = (content or "").partition("\n\n")
    return rest if sep else head


def pieces(db, user_id: Any) -> list[dict[str, Any]]:
    """The person's archived pieces, oldest first: key, title, url, published, text, and the passages' node ids."""
    from AINDY.db.dao.memory_node_dao import MemoryNodeDAO

    uid = str(user_id)
    grouped: dict[str, dict[str, Any]] = {}
    for node in MemoryNodeDAO(db).get_by_tags([SOURCE], limit=50_000, user_id=uid):
        if node.get("user_id") != uid or node.get("source") != SOURCE:
            continue  # the DAO can fall back to shared nodes; only the person's own writing
        extra = node.get("extra") or {}
        key = str(extra.get("drop_point_id") or "")
        if not key:
            continue
        piece = grouped.setdefault(key, {"key": key, "title": extra.get("title"), "url": extra.get("url"),
                                         "published": _date(extra.get("published")), "passages": []})
        piece["passages"].append((int(extra.get("chunk") or 0), node["id"], _body(node.get("content") or "")))
    out = []
    for piece in grouped.values():
        piece["passages"].sort()
        piece["text"] = "\n\n".join(text for _, _, text in piece["passages"])
        out.append(piece)
    return sorted(out, key=lambda p: (p["published"] or date.max, p["key"]))


def unread(db, user_id: Any) -> list[dict[str, Any]]:
    done = {k for (k,) in db.query(WorldviewRead.piece_key).filter(WorldviewRead.user_id == worldview._uid(user_id))}
    return [p for p in pieces(db, user_id) if p["key"] not in done]


# ── The model call ─────────────────────────────────────────────────────────────────────────

def _known(db, user_id: Any) -> tuple[list[str], list[str]]:
    rows = (db.query(Position.statement, Position.status).filter(Position.user_id == worldview._uid(user_id))
            .order_by(Position.created_at.desc()).all())
    held = [s for s, status in rows if status == "held"]
    known = (held + [s for s, status in rows if status not in ("held", "denied")])[:MAX_KNOWN]
    rejected = [s for s, status in rows if status == "denied"][:MAX_KNOWN]
    return known, rejected


def _messages(piece: dict[str, Any], known: list[str], rejected: list[str]) -> list[dict[str, str]]:
    system = _SYSTEM.format(max_positions=MAX_POSITIONS_PER_PIECE, max_quote=MAX_QUOTE)
    numbered = "\n".join(f"K{i}: {s}" for i, s in enumerate(known, start=1)) or "(none)"
    refused = "\n".join(f"- {s}" for s in rejected) or "(none)"
    user = (f"KNOWN\n{numbered}\n\nREJECTED\n{refused}\n\n"
            f"PIECE: {piece.get('title') or '(untitled)'} ({piece.get('published') or 'undated'})\n\n"
            f"{piece['text'][:MAX_PIECE_CHARS]}")
    return [{"role": "system", "content": system}, {"role": "user", "content": user}]


def _complete(messages: list[dict[str, str]], *, user_id: Any, db=None,
              purpose: str = "worldview_read") -> tuple[str, dict[str, Any]]:
    from AINDY.config import settings
    from AINDY.platform_layer.external_call_service import perform_external_call
    from AINDY.platform_layer.openai_client import chat_completion
    from apps._shared.provider_keys import llm_client
    from apps.masterplan.services.draft_service import _sampling

    model = _model()
    client = llm_client(user_id, db=db)  # whose key pays (FR-59)
    if db is not None:
        db.commit()  # nothing is pending; a transaction left open over a slow call is closed by postgres at 60 s
    completion = perform_external_call(
        service_name="openai", db=db, user_id=str(user_id), endpoint="chat.completions.create", model=model,
        method="openai.chat", extra={"purpose": purpose},
        operation=lambda: chat_completion(
            client, model=model, messages=messages, response_format={"type": "json_object"},
            timeout=max(float(settings.OPENAI_CHAT_TIMEOUT_SECONDS or 0), 120.0), **_sampling(model)),
    )
    usage = getattr(completion, "usage", None)
    spent = {"model": model, "input_tokens": getattr(usage, "prompt_tokens", None),
             "output_tokens": getattr(usage, "completion_tokens", None)}
    return (completion.choices[0].message.content or "").strip(), spent


def _parse(text: str) -> list[dict[str, str]]:
    match = re.search(r"\{.*\}", text or "", re.DOTALL)
    try:
        data = json.loads(match.group(0) if match else text)
    except (TypeError, ValueError):
        return []
    items = data.get("positions") if isinstance(data, dict) else None
    out = []
    for item in items if isinstance(items, list) else []:
        if isinstance(item, dict) and isinstance(item.get("statement"), str) and isinstance(item.get("quote"), str):
            same = item.get("same_as")
            out.append({"statement": item["statement"].strip(), "quote": item["quote"].strip(),
                        "same_as": same.strip().upper() if isinstance(same, str) else None})
    return out[:MAX_POSITIONS_PER_PIECE]


# ── Recording ──────────────────────────────────────────────────────────────────────────────

_SPACE = re.compile(r"\s+")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "—": "-", "–": "-"})


def _norm(text: str) -> str:
    return _SPACE.sub(" ", (text or "").translate(_QUOTES)).strip().lower()


def find_quote(piece: dict[str, Any], quote: str) -> str | None:
    """The id of the passage the quote is in, or None when the piece does not contain it word for word."""
    needle = _norm(quote)
    if len(needle) < 12 or len(quote) > MAX_QUOTE:
        return None
    for _, node_id, text in piece["passages"]:
        if needle in _norm(text):
            return str(node_id)
    return None


def _match(db, user_id: Any, statement: str, same_as: str | None = None,
           known: list[str] | None = None) -> Position | None:
    """The person's position this statement restates, if any (a denied one is refused before this): the one the model
    named (`same_as`, an index into the KNOWN list it was shown), else the same key, else the same words."""
    rows = (db.query(Position).filter(Position.user_id == worldview._uid(user_id), Position.status != "denied")
            .all())
    named = re.fullmatch(r"K(\d+)", same_as or "")
    if named and known and 1 <= int(named.group(1)) <= len(known):
        target = known[int(named.group(1)) - 1]
        hit = next((r for r in rows if r.statement == target), None)
        if hit is not None:
            return hit
    key = worldview.position_key(statement)
    return (next((r for r in rows if r.position_key == key), None)
            or next((r for r in rows if worldview._same_position(statement, r.statement)), None))


def record(db, user_id: Any, piece: dict[str, Any], found: list[dict[str, Any]], known: list[str] | None = None) -> int:
    """Propose what is new, add evidence to what is known; returns how many positions were kept. Does not commit."""
    kept = 0
    published = piece.get("published")
    for item in found:
        try:
            statement = worldview._clean(item["statement"])
        except ValueError:
            continue
        node_id = find_quote(piece, item["quote"])
        if node_id is None or worldview.is_refused(db, user_id, statement):
            continue
        row = _match(db, user_id, statement, item.get("same_as"), known)
        if row is None:
            row = Position(user_id=worldview._uid(user_id), statement=statement,
                           position_key=worldview.position_key(statement), status="proposed", source="writing",
                           first_stated=published, last_developed=published)
            db.add(row)
            db.flush()
        else:
            if published and (row.first_stated is None or published < row.first_stated):
                row.first_stated = published
            if published and (row.last_developed is None or published > row.last_developed):
                row.last_developed = published
            seen = db.query(PositionEvidence).filter(PositionEvidence.position_id == row.id,
                                                     PositionEvidence.memory_node_id == node_id).first()
            if seen is not None:
                continue
        db.add(PositionEvidence(position_id=row.id, memory_node_id=node_id, piece_url=piece.get("url"),
                                piece_title=piece.get("title"), quote=item["quote"].strip(), published_on=published))
        kept += 1
    return kept


def read_piece(db, user_id: Any, piece: dict[str, Any]) -> dict[str, Any]:
    """Read one piece: the model call, the proposals, the read recorded. Commits."""
    known, rejected = _known(db, user_id)
    text, spent = _complete(_messages(piece, known, rejected), user_id=user_id, db=db)
    found = _parse(text)
    kept = record(db, user_id, piece, found, known)
    db.add(WorldviewRead(user_id=worldview._uid(user_id), piece_key=piece["key"], piece_title=piece.get("title"),
                         found=len(found), kept=kept, read_at=datetime.now(timezone.utc), **spent))
    db.commit()
    return {"piece": piece.get("title"), "found": len(found), "kept": kept, **spent}


def read_unread(db, user_id: Any, limit: int) -> list[dict[str, Any]]:
    """Read up to `limit` unread pieces, oldest first. A key problem stops the run (the pieces stay unread); any other
    failure skips that piece for now."""
    from apps._shared.provider_keys import ProviderKeyProblem

    results = []
    for piece in unread(db, user_id)[: max(0, limit)]:
        try:
            results.append(read_piece(db, user_id, piece))
        except ProviderKeyProblem:
            db.rollback()
            raise
        except Exception as exc:  # one piece's failure is not the run's
            db.rollback()
            logger.warning("[worldview] reading %s failed: %s", piece.get("key"), exc)
            results.append({"piece": piece.get("title"), "error": str(exc)[:200]})
    return results


def readers(db) -> list[str]:
    """The people with archived writing."""
    from sqlalchemy import text

    rows = db.execute(text("select distinct user_id from memory_nodes where source = :s and user_id is not null"),
                      {"s": SOURCE}).fetchall()
    return [str(r[0]) for r in rows]


@outward_job
def worldview_read_tick() -> dict[str, Any]:
    """Scheduled: read a few unread pieces per person who can pay, then compare what is new with what they held before
    (`worldview_challenges`). Off (0 a tick) until the backfill is approved."""
    limit = per_tick()
    if limit <= 0:
        return {"skipped": True, "reason": "AINDY_WORLDVIEW_READ_PER_TICK is 0"}
    if not _tick_lock.acquire(blocking=False):
        return {"skipped": True, "reason": "running"}
    from AINDY.db.database import SessionLocal
    from apps._shared.provider_keys import can_pay

    db = SessionLocal()
    from apps.masterplan.services.worldview_challenges import find_challenges

    summary: dict[str, Any] = {"people": 0, "read": 0, "kept": 0, "challenges": 0}
    try:
        for user_id in readers(db):
            if not can_pay(user_id, "openai", db=db):
                continue
            summary["people"] += 1
            for result in read_unread(db, user_id, limit):
                summary["read"] += 0 if "error" in result else 1
                summary["kept"] += result.get("kept", 0)
            try:  # phase D: what was just read, and the catalogue a batch at a time until it has been compared
                summary["challenges"] += find_challenges(db, user_id)["added"]
            except Exception as exc:  # the reads stand; these positions stay due for the next tick
                db.rollback()
                logger.warning("[worldview] comparing positions failed: %s", exc)
    except Exception as exc:
        db.rollback()
        logger.warning("[worldview] read tick failed: %s", exc)
        summary["error"] = str(exc)[:200]
    finally:
        db.close()
        _tick_lock.release()
    return summary
