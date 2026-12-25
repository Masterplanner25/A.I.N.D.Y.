"""The owner's published writing, stored and made recallable — `WORK_MODEL_SPEC.md` §5, phase B.

Until this, RippleTrace knew 214 pieces by title, url, platform and date, and nothing they said.
The feeds delivered the text and ingestion kept a 2,000-character summary to extract themes, so
memory recall returned telemetry about the owner's work and never the work. The agent could not cite
a piece it had never read.

Verified per platform before building (2026-09-30):

| Platform | Pieces | Where the text comes from |
|---|---|---|
| DEV      | 143 | the public API, by the piece's own url (`/api/articles/{user}/{slug}` → `body_markdown`); the feed carries the newest 12 whole |
| Substack | 46  | the per-post API, by url (`/api/v1/posts/{slug}` → `body_html`), back to February 2025; the feed carries the newest 20 whole |
| Medium   | 10  | the feed only (`content:encoded`), which covers all ten |
| YouTube  | 15  | no text without transcripts: out of scope (§5.2), recorded as `none` |

Three steps, each resumable:

1. **Keep** — a feed poll keeps a body that is the article (`keep_feed_content`), going forward.
2. **Backfill** — pieces with no text are fetched from their platform, a batch at a time.
3. **Remember** — stored text is chunked into memory nodes, source `published_work`, tagged with
   the piece, its series and the owner's Works for that series. Rewritten only when the text changes.
   A piece cross-posted under the same title is remembered once, from its earliest copy, whose
   header names the others (`collapse_cross_posts`). On 2026-10-10 30 of the owner's pieces were
   on two platforms (DEV with Substack or Medium) and recall returned both copies of each, spending
   two of its slots on one argument. The copies' text differs slightly per platform, so matching
   on content would not catch them; the title does.

A scheduled job runs 2 and 3 until the catalogue is done, then only for what is new.
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
import threading
import time
from datetime import datetime, timezone
from html import unescape
from typing import Any, Callable
from urllib.parse import urlparse

from sqlalchemy.orm import Session

from apps.rippletrace.drop import DropPointDB
from apps._shared.environment import outward_job

logger = logging.getLogger(__name__)

#: A piece's text, at most. The catalogue measured 5-11k characters a piece; the cap is for the
#: outlier, not the norm (HEALTH-EVENT-VOLUME-1 is the reminder of what unbounded text costs).
CONTENT_MAX_CHARS = 50_000
#: A feed body shorter than this is an excerpt, not the article (Substack's description is ~50).
FEED_MIN_CHARS = 1_500
#: One memory node's text, about a screen of prose: long enough to carry an argument, short enough
#: that recall returns the passage and not the whole piece.
CHUNK_CHARS = 1_500
#: Pieces per step per run, and the pause between platform requests.
BATCH = 40
REQUEST_PAUSE_SECONDS = 0.5
JOB_INTERVAL_MINUTES = 10
MEMORY_SOURCE = "published_work"

_archive_lock = threading.Lock()
#: A fetch failure that will not get better: the piece is gone, so it is marked, not retried.
_GONE = re.compile(r"HTTP (?:404|410)\b")


def _uid(user_id):
    """The owner id as the drop_points column stores it (routes hand a string)."""
    import uuid

    return user_id if isinstance(user_id, uuid.UUID) else uuid.UUID(str(user_id))


# ── Text ──────────────────────────────────────────────────────────────────────────────────

_BLOCK_END = re.compile(r"</(?:p|div|h[1-6]|li|blockquote|pre|tr|section|article)\s*>|<br\s*/?>", re.I)
_TAG = re.compile(r"<[^>]+>")


#: DEV's `body_markdown` opens with the post's front matter (`---\ntitle: …\n---`) and carries image
#: links; both were stored as text on 2026-09-30 and became the opening of every first chunk.
_FRONT_MATTER = re.compile(r"\A\s*---\s*\n.*?\n---\s*\n", re.S)
_MD_IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)")
_HTML_IMAGE = re.compile(r"<img\b[^>]*>", re.I)


def to_text(raw: str | None) -> str:
    """HTML or markdown to plain text, keeping paragraph breaks (chunking splits on them). Front
    matter and images are dropped: they are not what the piece says."""
    text = _FRONT_MATTER.sub("", raw or "", count=1)
    text = _HTML_IMAGE.sub(" ", _MD_IMAGE.sub(" ", text))
    if "<" in text and ">" in text:
        text = _BLOCK_END.sub("\n\n", text)
        text = re.sub(r"<(script|style)\b.*?</\1>", " ", text, flags=re.I | re.S)
        text = _TAG.sub(" ", text)
    text = unescape(text)
    lines = [re.sub(r"[ \t ]+", " ", line).strip() for line in text.splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def store_content(row: DropPointDB, text: str, source: str, links: list[str] | None = None) -> bool:
    """Keep a piece's text on its drop point. Returns whether the TEXT changed. Does not commit.

    ``links`` are the links read from the raw body before it became text (`piece_links`). They are
    kept whenever given, even when the text is unchanged: a re-fetch made only to recover links must
    still store them."""
    if links is not None:
        row.content_links = list(links)
    text = (text or "").strip()[:CONTENT_MAX_CHARS]
    if not text:
        return False
    digest = _hash(text)
    if row.content_hash == digest:
        return False
    row.content_text = text
    row.content_source = source
    row.content_hash = digest
    row.content_fetched_at = datetime.now(timezone.utc)
    return True


def piece_links(raw: str | None) -> list[str]:
    """The links the writer made, read from a piece's raw body (HTML or markdown), as written."""
    from apps.rippletrace.services.links import extract_links

    return extract_links(raw or "")


def keep_feed_content(row: DropPointDB, raw: str | None) -> bool:
    """Step 1: keep a feed body when it is the article, not an excerpt, with its links."""
    text = to_text(raw)
    if len(text) < FEED_MIN_CHARS:
        return False
    return store_content(row, text, "feed", links=piece_links(raw))


# ── Step 2: backfill from each platform ───────────────────────────────────────────────────


def _get_json(url: str, *, db=None, user_id=None) -> Any:
    from apps.rippletrace.services.content_fetch import fetch_url

    result = fetch_url(url, db=db, user_id=user_id, purpose="rippletrace_content_archive")
    return json.loads(result.text)


def _dev_text(row: DropPointDB, *, db=None) -> str | None:
    parts = [p for p in urlparse(row.url or "").path.split("/") if p]
    if len(parts) < 2:
        return None
    data = _get_json(f"https://dev.to/api/articles/{parts[0]}/{parts[1]}", db=db, user_id=row.user_id)
    return data.get("body_markdown") or data.get("body_html")


def _substack_text(row: DropPointDB, *, db=None) -> str | None:
    parsed = urlparse(row.url or "")
    parts = [p for p in parsed.path.split("/") if p]
    if len(parts) < 2 or parts[0] != "p":
        return None
    data = _get_json(f"https://{parsed.netloc}/api/v1/posts/{parts[1]}", db=db, user_id=row.user_id)
    return data.get("body_html")


def _medium_texts(db: Session, user_id) -> dict[str, str]:
    """Medium's text is only in its feed: url → body for every Medium source the owner registered."""
    from apps.rippletrace.content_source import ContentSourceDB
    from apps.rippletrace.services.content_fetch import fetch_url, normalize_url, parse_feed

    out: dict[str, str] = {}
    for source in db.query(ContentSourceDB).filter(ContentSourceDB.user_id == user_id,
                                                     ContentSourceDB.platform == "Medium").all():
        feed = parse_feed(fetch_url(source.feed_url, db=db, user_id=user_id).text, source.feed_url)
        for entry in feed.entries:
            if entry.content:
                out[normalize_url(entry.url)] = entry.content
    return out


def _platform_fetchers(db: Session, user_id) -> dict[str, Callable[[DropPointDB], str | None]]:
    medium: dict[str, str] | None = None

    def medium_text(row: DropPointDB) -> str | None:
        nonlocal medium
        if medium is None:
            medium = _medium_texts(db, user_id)
        from apps.rippletrace.services.content_fetch import normalize_url

        return medium.get(normalize_url(row.url or ""))

    return {
        "DEV": lambda row: _dev_text(row, db=db),
        "Substack": lambda row: _substack_text(row, db=db),
        "Medium": medium_text,
    }


def backfill_content(
    db: Session, *, user_id, limit: int = BATCH,
    fetchers: dict[str, Callable[[DropPointDB], str | None]] | None = None,
    pause: float = REQUEST_PAUSE_SECONDS,
) -> dict:
    """Step 2: fetch the text of pieces that have none, newest first. A platform that answers with
    no text marks the piece `none` so it is not asked again; a failed request leaves it for the next
    run. Commits."""
    user_id = _uid(user_id)
    fetchers = fetchers if fetchers is not None else _platform_fetchers(db, user_id)
    rows = (
        db.query(DropPointDB)
        .filter(DropPointDB.user_id == user_id, DropPointDB.content_source.is_(None))
        .order_by(DropPointDB.date_dropped.desc().nullslast())
        .limit(limit)
        .all()
    )
    out = {"fetched": 0, "none": 0, "failed": 0}
    for row in rows:
        fetch = fetchers.get(row.platform or "")
        if fetch is None:
            row.content_source = "none"  # YouTube and anything without a text source
            out["none"] += 1
            continue
        try:
            raw = fetch(row)
        except Exception as exc:
            if _GONE.search(str(exc)):
                row.content_source = "none"  # deleted or moved: asking again will not help
                out["none"] += 1
            else:
                out["failed"] += 1  # transient: left for the next run
                logger.info("[content_archive] %s not fetched (%s): %s", row.url, row.platform, exc)
            continue
        finally:
            if pause:
                time.sleep(pause)
        if store_content(row, to_text(raw), "api" if row.platform != "Medium" else "feed", links=piece_links(raw)):
            out["fetched"] += 1
        else:
            row.content_source = "none"
            out["none"] += 1
    db.commit()
    return out


def backfill_links(
    db: Session, *, user_id,
    fetchers: dict[str, Callable[[DropPointDB], str | None]] | None = None,
    pause: float = REQUEST_PAUSE_SECONDS,
) -> dict:
    """Keep the links of pieces stored before `content_links` existed (ARTICLE_ANSWERS_SPEC decision 2).

    * **DEV, text from its API**: markdown that kept its links, so they are read from it. No fetch.
    * **DEV, text from the feed**: HTML that lost its links, so the raw body is fetched like Substack.
    * **Substack and Medium**: their text was stored from HTML, which `to_text` stripped. The raw body
      is fetched once more through the same platform fetchers ingestion uses. Medium's text comes only
      from its feed, which carries recent posts, so an older Medium piece can be ``unavailable``.

    Only pieces with stored text and no links yet. A piece whose raw body cannot be fetched is left
    NULL and counted, never given an empty list it did not earn. Commits.
    """
    user_id = _uid(user_id)
    rows = (
        db.query(DropPointDB)
        .filter(DropPointDB.user_id == user_id, DropPointDB.content_hash.isnot(None),
                DropPointDB.content_links.is_(None))
        .all()
    )
    out: dict[str, dict[str, int]] = {}
    fetchers = fetchers if fetchers is not None else _platform_fetchers(db, user_id)
    for row in rows:
        platform = row.platform or "other"
        tally = out.setdefault(platform, {"from_text": 0, "fetched": 0, "unavailable": 0, "failed": 0})
        # Only DEV text that came from its API is markdown with its links intact. DEV text kept from
        # the feed was HTML, and `to_text` stripped its links (found 2026-11-08: 19 pieces), so it is
        # re-fetched like Substack.
        if platform == "DEV" and row.content_source == "api":
            row.content_links = piece_links(row.content_text)
            tally["from_text"] += 1
            continue
        fetch = fetchers.get(platform)
        if fetch is None:
            tally["unavailable"] += 1
            continue
        try:
            raw = fetch(row)
        except Exception as exc:
            tally["failed"] += 1
            logger.info("[content_archive] links for %s not fetched: %s", row.url, exc)
            continue
        finally:
            if pause:
                time.sleep(pause)
        if not raw:
            tally["unavailable"] += 1
            continue
        store_content(row, to_text(raw), row.content_source or "api", links=piece_links(raw))
        tally["fetched"] += 1
    db.commit()
    return out


# ── Step 3: remember ──────────────────────────────────────────────────────────────────────


def chunk_text(text: str, size: int = CHUNK_CHARS) -> list[str]:
    """Paragraphs packed to about `size`; a paragraph longer than that is cut at sentence ends."""
    pieces: list[str] = []
    for paragraph in (p.strip() for p in text.split("\n\n")):
        if not paragraph:
            continue
        if len(paragraph) <= size:
            pieces.append(paragraph)
            continue
        sentence_run = ""
        for sentence in re.split(r"(?<=[.!?])\s+", paragraph):
            if sentence_run and len(sentence_run) + len(sentence) + 1 > size:
                pieces.append(sentence_run)
                sentence_run = ""
            sentence_run = f"{sentence_run} {sentence}".strip()
            while len(sentence_run) > size:
                pieces.append(sentence_run[:size])
                sentence_run = sentence_run[size:]
        if sentence_run:
            pieces.append(sentence_run)
    chunks: list[str] = []
    current = ""
    for piece in pieces:
        if current and len(current) + len(piece) + 2 > size:
            chunks.append(current)
            current = piece
        else:
            current = f"{current}\n\n{piece}" if current else piece
    if current:
        chunks.append(current)
    return chunks


def _series_and_works(db: Session, user_id) -> tuple[dict[str, str], dict[str, list[str]]]:
    """Confirmed series by normalised name → container id, and container id → the owner's Works."""
    from AINDY.platform_layer.registry import get_job
    from apps.rippletrace.container import CONTAINER_CONFIRMED, ContainerDB
    from apps.rippletrace.services.container_service import _normalize

    containers = db.query(ContainerDB).filter(ContainerDB.user_id == user_id,
                                              ContainerDB.status == CONTAINER_CONFIRMED).all()
    series = {_normalize(c.name): c.id for c in containers}
    works_job = get_job("masterplan.works_by_container")
    works = works_job(user_id=str(user_id), db=db) if works_job else {}
    return series, works or {}


def _tags_for(row: DropPointDB, series: dict[str, str], works: dict[str, list[str]], names: dict[str, str]) -> list[str]:
    from apps.rippletrace.services.container_service import _normalize

    tags = [MEMORY_SOURCE, (row.platform or "web").lower(), f"drop:{row.id}"]
    for entity in (e.strip() for e in (row.tagged_entities or "").split(",") if e.strip()):
        container_id = series.get(_normalize(entity))
        if container_id:
            tags.append(f"series:{names[container_id]}")
            tags.extend(f"work:{work}" for work in works.get(container_id, []))
    return list(dict.fromkeys(tags))


def copy_order(row: DropPointDB) -> tuple:
    """Earliest published first; on a tie, the copy whose text was stored first, then the id.

    Feeds often give a cross-post the same timestamp on every platform. Until 2026-11-02 the id
    broke that tie, so a copy fetched a day later could sort first and take over: the earlier copy's
    memory was rewritten onto it, and its drafts were queued on a copy that had none."""
    return (row.date_dropped is None, row.date_dropped or datetime.max,
            row.content_fetched_at is None, row.content_fetched_at or datetime.max.replace(tzinfo=timezone.utc),
            row.id)


def _cross_post_groups(rows: list[DropPointDB]) -> list[list[DropPointDB]]:
    """Pieces sharing a title, in `copy_order`: the first is remembered, the rest are its copies."""
    from apps.rippletrace.services.container_service import _normalize

    by_title: dict[str, list[DropPointDB]] = {}
    for row in rows:
        key = _normalize(row.title or "")
        if key:
            by_title.setdefault(key, []).append(row)
    return [sorted(members, key=copy_order)
            for members in by_title.values() if len(members) > 1]


def _stored_pieces(db: Session, user_id) -> list[DropPointDB]:
    """Every piece with text, without the text: grouping needs titles and hashes, and this runs on
    every job tick."""
    from sqlalchemy.orm import load_only

    return (
        db.query(DropPointDB)
        .options(load_only(DropPointDB.id, DropPointDB.title, DropPointDB.platform, DropPointDB.url,
                           DropPointDB.date_dropped, DropPointDB.content_fetched_at, DropPointDB.content_hash,
                           DropPointDB.content_memory_hash))
        .filter(DropPointDB.user_id == user_id, DropPointDB.content_hash.isnot(None))
        .all()
    )


def collapse_cross_posts(db: Session, *, user_id) -> int:
    """Keep one copy of a cross-posted piece in memory: delete the later copies' chunks and mark them
    remembered, since the earliest copy carries the argument. When a copy is collapsed, the earliest
    copy's memory becomes due, so its header is rewritten to name the copy. Returns how many copies
    were collapsed this call; 0 once the catalogue is settled. Commits when it changes anything."""
    from AINDY.db.dao.memory_node_dao import MemoryNodeDAO

    user_id = _uid(user_id)
    copies = {row.id: (row, members[0]) for members in _cross_post_groups(_stored_pieces(db, user_id))
              for row in members[1:]}
    if not copies:
        return 0
    dao = MemoryNodeDAO(db)
    owner = str(user_id)
    had_chunks: set[str] = set()
    for node in dao.get_by_tags([f"drop:{drop_id}" for drop_id in copies], limit=10_000, mode="OR", user_id=owner):
        if dao.delete_by_id(str(node["id"]), user_id=owner):
            had_chunks.update(t[len("drop:"):] for t in node.get("tags") or [] if t.startswith("drop:"))
    collapsed = 0
    for drop_id, (row, earliest) in copies.items():
        if drop_id in had_chunks or row.content_memory_hash != row.content_hash:
            row.content_memory_hash = row.content_hash
            earliest.content_memory_hash = None
            collapsed += 1
    if collapsed:
        db.commit()
    return collapsed


def remember_piece(db: Session, row: DropPointDB, tags: list[str], also: list[DropPointDB] = ()) -> int:
    """Replace a piece's memory chunks with ones written from its current text. `also` are its
    cross-posted copies, named in the header so recall still says where else it ran. Does not commit."""
    from AINDY.db.dao.memory_node_dao import MemoryNodeDAO

    dao = MemoryNodeDAO(db)
    user_id = str(row.user_id)
    for node in dao.get_by_tags([f"drop:{row.id}"], limit=500, user_id=user_id):
        dao.delete_by_id(str(node["id"]), user_id=user_id)
    chunks = chunk_text(row.content_text or "")
    published = row.date_dropped.date().isoformat() if row.date_dropped else "undated"
    also_on = f"; also on {', '.join(c.platform or 'web' for c in also)}" if also else ""
    for index, chunk in enumerate(chunks, start=1):
        header = f"{row.title} ({row.platform}, {published}{also_on}; part {index} of {len(chunks)})"
        dao.save(
            content=f"{header}\n\n{chunk}",
            source=MEMORY_SOURCE,
            tags=tags,
            user_id=user_id,
            node_type="insight",
            extra={"drop_point_id": row.id, "url": row.url, "title": row.title, "platform": row.platform,
                   "published": published, "chunk": index, "chunks": len(chunks), "content_hash": row.content_hash,
                   "also_published": [{"platform": c.platform, "url": c.url} for c in also]},
            commit=False,
        )
    row.content_memory_hash = row.content_hash
    return len(chunks)


def remember_content(db: Session, *, user_id, limit: int = BATCH) -> dict:
    """Step 3: write memory for pieces whose text is newer than their memory. Commits per piece."""
    from apps.rippletrace.container import ContainerDB

    user_id = _uid(user_id)
    rows = (
        db.query(DropPointDB)
        .filter(DropPointDB.user_id == user_id, DropPointDB.content_hash.isnot(None),
                (DropPointDB.content_memory_hash.is_(None)) | (DropPointDB.content_memory_hash != DropPointDB.content_hash))
        .order_by(DropPointDB.date_dropped.desc().nullslast())
        .limit(limit)
        .all()
    )
    if not rows:
        return {"remembered": 0, "chunks": 0}
    series, works = _series_and_works(db, user_id)
    names = {c.id: c.name for c in db.query(ContainerDB).filter(ContainerDB.user_id == user_id).all()}
    groups = _cross_post_groups(_stored_pieces(db, user_id))
    also = {members[0].id: members[1:] for members in groups}
    copies = {row.id for members in groups for row in members[1:]}
    remembered = chunks = 0
    for row in rows:
        if row.id in copies:
            continue  # remembered through its earliest copy; collapse_cross_posts marks it
        try:
            chunks += remember_piece(db, row, _tags_for(row, series, works, names), also.get(row.id, []))
            db.commit()
            remembered += 1
        except Exception as exc:
            db.rollback()
            logger.warning("[content_archive] memory for %s not written: %s", row.id, exc)
    return {"remembered": remembered, "chunks": chunks}


# ── Status and the scheduled job ──────────────────────────────────────────────────────────


def archive_status(db: Session, *, user_id) -> dict:
    """What is stored and recallable, per platform."""
    user_id = _uid(user_id)
    rows = db.query(DropPointDB.platform, DropPointDB.content_source, DropPointDB.content_hash,
                    DropPointDB.content_memory_hash).filter(DropPointDB.user_id == user_id).all()
    platforms: dict[str, dict[str, int]] = {}
    for platform, source, digest, memory in rows:
        entry = platforms.setdefault(platform or "web", {"pieces": 0, "stored": 0, "recallable": 0, "no_text": 0})
        entry["pieces"] += 1
        entry["stored"] += int(digest is not None)
        entry["recallable"] += int(digest is not None and memory == digest)
        entry["no_text"] += int(source == "none")
    totals = {key: sum(p[key] for p in platforms.values()) for key in ("pieces", "stored", "recallable", "no_text")}
    # A cross-posted copy counts as recallable: its argument is, through the earliest copy.
    cross_posted = sum(len(members) - 1 for members in _cross_post_groups(_stored_pieces(db, user_id)))
    return {**totals, "pending": totals["pieces"] - totals["stored"] - totals["no_text"],
            "cross_posted": cross_posted, "platforms": platforms}


def reclean_stored(db: Session, *, user_id) -> int:
    """Re-clean text stored before `to_text` dropped front matter and images. The hash changes, so
    step 3 rewrites those pieces' memory on its own. Idempotent: clean text comes back unchanged."""
    user_id = _uid(user_id)
    rows = (
        db.query(DropPointDB)
        .filter(DropPointDB.user_id == user_id, DropPointDB.content_text.isnot(None),
                DropPointDB.content_text.like("---%") | DropPointDB.content_text.like("%![%")
                | DropPointDB.content_text.ilike("%<img%"))
        .all()
    )
    changed = sum(1 for row in rows if store_content(row, to_text(row.content_text), row.content_source or "api"))
    if changed:
        db.commit()
    return changed


def archive_step(db: Session, *, user_id, limit: int = BATCH, fetchers=None, pause: float = REQUEST_PAUSE_SECONDS) -> dict:
    """One batch of both steps for one owner, then where things stand. Cross-posts are collapsed
    after the fetch, which can make an older copy the earliest, and before memory is written."""
    recleaned = reclean_stored(db, user_id=user_id)
    fetched = backfill_content(db, user_id=user_id, limit=limit, fetchers=fetchers, pause=pause)
    collapsed = collapse_cross_posts(db, user_id=user_id)
    remembered = remember_content(db, user_id=user_id, limit=limit)
    return {**fetched, **remembered, "recleaned": recleaned, "collapsed": collapsed,
            "status": archive_status(db, user_id=user_id)}


@outward_job
def archive_published_work() -> dict:
    """Scheduled job body: one batch per owner with pieces to fetch or remember. Its own session and a
    non-blocking guard, like the feed poll, since the scheduler does not prevent overlap."""
    if not _archive_lock.acquire(blocking=False):
        return {"skipped": True, "reason": "already_running"}
    from AINDY.db.database import SessionLocal

    db = SessionLocal()
    summary: dict[str, Any] = {"owners": 0, "fetched": 0, "remembered": 0, "chunks": 0, "recleaned": 0,
                               "collapsed": 0, "skipped": False}
    try:
        # Every owner with a piece to fetch or any stored text. Stored text alone qualifies because a
        # cross-post is found by title, which SQL cannot group the way `_normalize` does; a settled
        # owner costs a few small queries a tick (collapse_cross_posts returns 0).
        owners = {
            row[0] for row in db.query(DropPointDB.user_id).filter(
                DropPointDB.user_id.isnot(None),
                DropPointDB.content_source.is_(None) | DropPointDB.content_hash.isnot(None),
            ).distinct()
        }
        from apps.rippletrace.services.archive_nodus import archive_owner

        from apps.rippletrace.services.piece_themes import refresh_if_due

        summary["via_nodus"] = 0
        summary["themes_changed"] = 0
        for owner in owners:
            outcome, via = archive_owner(db, owner)
            summary["owners"] += 1
            summary["via_nodus"] += via == "nodus"
            for key in ("fetched", "remembered", "chunks", "recleaned", "collapsed"):
                summary[key] += int(outcome.get(key) or 0)
            # After the batch, so a piece whose text just arrived is themed from it (WORK_MODEL_SPEC §11.2).
            summary["themes_changed"] += int(refresh_if_due(db, owner).get("changed") or 0)
    except Exception as exc:
        logger.warning("[content_archive] run failed: %s", exc)
        summary["error"] = str(exc)
    finally:
        db.close()
        _archive_lock.release()
    return summary
