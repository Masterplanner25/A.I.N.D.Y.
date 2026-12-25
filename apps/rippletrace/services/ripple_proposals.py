"""The agent's RippleTrace tools: read a piece, find pieces, propose a change (AGENT_DOMAIN_ACCESS_SPEC §11.2, phases B
and C; decisions taken 2026-12-22).

**Reading** (`rippletrace.read_piece`, `rippletrace.find_pieces`) is stored data only: a piece's text, what it answers,
its links to and from the owner's other pieces, its series neighbours, its citations and its share drafts. No fetch,
no model call.

**Proposing** (`rippletrace.propose`), one change at a time with why:
- ``link``: piece A should link to piece B (an orphan, a missing series neighbour). The owner edits A on its
  platform, so accepting adds a task with both addresses; completing the task is how it is marked done (decision 7:
  a stored piece is not re-fetched on a schedule, so the link cannot be seen to appear);
- ``share_drafts``: an older piece that never had drafts (or whose drafts failed). Accepting queues it through the
  owner's own "make share drafts" path (`share_drafts.queue_piece`);
- ``citation``: a page the agent came across, in a run it was already doing, that seems to cite a piece. Accepting
  runs the verifier (`citation_record.record_citation`): the page, not the agent, decides whether it counts. The
  agent never searches for citations (decision 4; the paid discovery was retired 2026-09-16).

Nothing changes until the owner accepts it beside the piece. A dismissed proposal is not made again, an open one goes
stale when its subject changes, and five wait at most (decision 6).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from apps.rippletrace.drop import DropPointDB, PingDB
from apps.rippletrace.ripple_proposal import RippleProposal
from apps.rippletrace.services.container_service import _normalize as _normalize_title

MAX_OPEN = 5
WHY_MAX = 600
NOTE_MAX = 600
TEXT_CHARS = 15000
FIND_LIMIT = 20
DISMISSED_SHOWN_DAYS = 90
OPEN, ACCEPTED, DISMISSED, STALE = "open", "accepted", "dismissed", "stale"
KINDS = ("link", "share_drafts", "citation")


class RippleProposalRefused(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _norm(text: Any) -> str:
    return " ".join(str(text or "").split())


def _uid(user_id: Any) -> uuid.UUID | None:
    if user_id is None:
        return None
    try:
        return user_id if isinstance(user_id, uuid.UUID) else uuid.UUID(str(user_id))
    except ValueError:
        return None


def _key(row: DropPointDB) -> str:
    return _normalize_title(row.title or "") or f"id:{row.id}"


def _canonical(db: Session, owner, ref: Any) -> DropPointDB | None:
    """The caller's piece named by a copy's id, a copy's address or its title: its earliest copy, where share drafts
    and answers live."""
    ref = _norm(ref)
    if not ref or owner is None:
        return None
    mine = db.query(DropPointDB).filter(DropPointDB.user_id == owner)
    row = mine.filter(DropPointDB.id == ref).first()
    if row is None and "://" in ref:
        from apps.rippletrace.public import resolve_own_piece

        found = resolve_own_piece(db, user_id=owner, ref=ref)
        if found is not None:
            row = next((r for r in mine.all() if _key(r) == found["key"]), None)
    if row is None:
        wanted = _normalize_title(ref)
        row = next((r for r in mine.all() if _key(r) == wanted), None)
    if row is None:
        return None
    copies = [r for r in mine.all() if _key(r) == _key(row)]
    return min(copies, key=lambda r: (r.date_dropped is None, r.date_dropped or datetime.max, r.id))


def _iso(value) -> str | None:
    return value.isoformat() if value is not None else None


# ── reading ──────────────────────────────────────────────────────────────────────────────────────────────────────

def read_piece(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    """`rippletrace.read_piece`: one piece as stored. No fetch, no model call."""
    from apps.rippletrace.services.piece_answers import get_piece_answers
    from apps.rippletrace.services.piece_links import piece_link_report

    owner = _uid(user_id)
    row = _canonical(db, owner, args.get("piece"))
    if row is None:
        return {"found": False, "piece": None}
    links = piece_link_report(db, owner, row.id)
    answers = get_piece_answers(db, owner, row.id)
    pings = (db.query(PingDB).filter(PingDB.drop_point_id == row.id, PingDB.user_id == owner)
             .order_by(PingDB.date_detected.desc()).limit(10).all())
    text = row.content_text or ""

    def brief(p: dict) -> dict:
        return {"title": p["title"], "published": p.get("published"),
                "url": next((c["url"] for c in p.get("copies") or [] if c.get("url")), None)}

    return {"found": True, "piece": {
        "id": row.id, "title": row.title or "", "published": _iso(row.date_dropped), "url": row.url,
        "copies": [r.url for r in db.query(DropPointDB).filter(DropPointDB.user_id == owner).all()
                   if _key(r) == _key(row) and r.url],
        "text": text[:TEXT_CHARS], "truncated": len(text) > TEXT_CHARS, "text_stored": bool(text),
        "answers": [a.get("question") if isinstance(a, dict) else a for a in (answers.get("answers") or [])][:12],
        "links_to": [brief(p) for p in links.get("links_to") or []],
        "linked_from": [brief(p) for p in links.get("linked_from") or []],
        "series": [{"name": s["name"], "position": s["position"], "of": s["of"],
                    "previous": s["previous"]["title"] if s.get("previous") else None,
                    "previous_links_here": bool(s.get("previous") and s["previous"]["it_links_here"]),
                    "next": s["next"]["title"] if s.get("next") else None,
                    "links_to_next": bool(s.get("next") and s["next"]["this_links_to_it"])}
                   for s in links.get("series") or []],
        "citations": [{"url": p.external_url, "verification": p.verification} for p in pings],
        "share_drafts": row.share_drafts or "due",
    }}


def find_pieces(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    """`rippletrace.find_pieces`: the caller's pieces by series, Work, words in the title or themes, or those no other
    piece of theirs links to. One entry per piece (copies together), newest first."""
    from apps.rippletrace.services.agent_context import _works_by_series
    from apps.rippletrace.services.piece_links import _confirmed_series, _pieces, _resolver, _targets

    owner = _uid(user_id)
    if owner is None:
        return {"pieces": [], "total": 0}
    pieces = _pieces(db, owner)
    series_names = _confirmed_series(db, owner)
    chosen = list(pieces.values())
    series = _normalize_title(args.get("series") or "")
    if series:
        chosen = [p for p in chosen if series in p["entities"]]
    work = _norm(args.get("work")).lower()
    if work:
        tied = {s for s, works in _works_by_series(db, owner).items() if work in {w.lower() for w in works}}
        chosen = [p for p in chosen if p["entities"] & tied]
    words = _norm(args.get("text")).lower()
    if words:
        # What the text says and what the author tagged it, both: either is how someone would name the piece.
        themes = {r.id: f"{r.core_themes or ''},{r.declared_themes or ''}"
                  for r in db.query(DropPointDB.id, DropPointDB.core_themes, DropPointDB.declared_themes)
                  .filter(DropPointDB.user_id == owner).all()}
        chosen = [p for p in chosen if words in p["title"].lower()
                  or any(words in themes.get(c["id"], "").lower() for c in p["copies"])]
    if args.get("orphans"):
        resolver = _resolver(pieces)
        inbound = set()
        for p in pieces.values():
            inbound |= _targets(p, resolver)[0]
        chosen = [p for p in chosen if p["key"] not in inbound]
    chosen.sort(key=lambda p: p["date"] or datetime.min, reverse=True)
    limit = max(1, min(int(args.get("limit") or 10), FIND_LIMIT))
    return {"total": len(chosen), "pieces": [{
        "id": min(p["copies"], key=lambda c: c["id"])["id"], "title": p["title"],
        "published": p["date"].date().isoformat() if p["date"] else None,
        "url": next((c["url"] for c in p["copies"] if c["url"]), None),
        "series": sorted(series_names[e] for e in p["entities"] if e in series_names),
    } for p in chosen[:limit]]}


# ── staleness ────────────────────────────────────────────────────────────────────────────────────────────────────

def _links_from(db: Session, owner, a: DropPointDB, b_key: str) -> bool:
    from apps.rippletrace.services.piece_links import _pieces, _resolver, _targets

    pieces = _pieces(db, owner)
    me = pieces.get(_key(a))
    return me is not None and b_key in _targets(me, _resolver(pieces))[0]


def _cited(db: Session, row: DropPointDB, url: str) -> bool:
    from apps.rippletrace.services.ripple_detection import ping_id_for

    return db.query(PingDB).filter(PingDB.id == ping_id_for(row.id, url), PingDB.drop_point_id == row.id).first() \
        is not None


def _still_applies(db: Session, prop: RippleProposal) -> bool:
    from apps.rippletrace.services.share_drafts import FAILED, SKIPPED

    row = db.query(DropPointDB).filter(DropPointDB.id == prop.drop_point_id).first()
    if row is None:
        return False
    change = prop.change or {}
    if prop.kind == "link":
        return not _links_from(db, prop.user_id, row, change.get("to_key"))
    if prop.kind == "share_drafts":
        return row.share_drafts in (SKIPPED, FAILED)
    return not _cited(db, row, change.get("url") or "")


def refresh(db: Session, owner) -> None:
    changed = False
    for prop in db.query(RippleProposal).filter(RippleProposal.user_id == owner, RippleProposal.status == OPEN).all():
        if not _still_applies(db, prop):
            prop.status, prop.decided_at = STALE, _now()
            changed = True
    if changed:
        db.commit()


# ── the agent's half ─────────────────────────────────────────────────────────────────────────────────────────────

def propose(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    """Store one proposal, or say why not. A refusal is a reason the run reads, never an error."""
    try:
        return _propose(db, user_id, dict(args or {}))
    except RippleProposalRefused as exc:
        return {"proposed": False, "proposal_id": None, "reason": str(exc)}


def _propose(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    from apps.rippletrace.services.content_fetch import normalize_url
    from apps.rippletrace.services.share_drafts import FAILED, SKIPPED

    owner = _uid(user_id)
    kind = _norm(args.get("kind")).lower()
    why = _norm(args.get("why"))[:WHY_MAX]
    if kind not in KINDS:
        raise RippleProposalRefused("kind is link, share_drafts or citation")
    if not why:
        raise RippleProposalRefused("say why, in a sentence or two: the user decides from it")
    row = _canonical(db, owner, args.get("piece") or args.get("from"))
    if row is None:
        raise RippleProposalRefused("no such piece of the user's; name it by id, title or address")
    refresh(db, owner)

    if kind == "link":
        target = _canonical(db, owner, args.get("to"))
        if target is None:
            raise RippleProposalRefused("the piece to link to must be one of the user's, by id, title or address")
        if _key(target) == _key(row):
            raise RippleProposalRefused("a piece cannot link to itself")
        if _links_from(db, owner, row, _key(target)):
            raise RippleProposalRefused(f"{row.title!r} already links to {target.title!r}")
        change = {"from_title": row.title, "from_url": row.url, "to_title": target.title, "to_url": target.url,
                  "to_key": _key(target)}
        key = f"link:{_key(row)}:{_key(target)}"
    elif kind == "share_drafts":
        if row.share_drafts not in (SKIPPED, FAILED):
            state = {None: "already queued", "made": "already written"}.get(row.share_drafts, row.share_drafts)
            raise RippleProposalRefused(f"{row.title!r} has share drafts {state}")
        if not row.content_hash:
            raise RippleProposalRefused(f"{row.title!r} has no stored text to write drafts from")
        change = {"title": row.title, "url": row.url}
        key = f"share:{_key(row)}"
    else:
        url = str(args.get("url") or "").strip()
        if "://" not in url:
            raise RippleProposalRefused("a citation needs the address of the page that cites the piece")
        from apps.rippletrace.public import resolve_own_piece

        if resolve_own_piece(db, user_id=owner, ref=url) is not None:
            raise RippleProposalRefused("that address is one of the user's own pieces, not a page citing it")
        if _cited(db, row, url):
            raise RippleProposalRefused("that page is already recorded for this piece")
        change = {"title": row.title, "url": url}
        key = f"cite:{_key(row)}:{normalize_url(url)}"[:600]

    mine = db.query(RippleProposal).filter(RippleProposal.user_id == owner)
    same = mine.filter(RippleProposal.proposal_key == key, RippleProposal.status == OPEN).first()
    if same is not None:
        return {"proposed": False, "proposal_id": same.id, "reason": "already proposed; it is waiting for the user"}
    dismissed = (mine.filter(RippleProposal.proposal_key == key, RippleProposal.status == DISMISSED)
                 .order_by(RippleProposal.decided_at.desc()).first())
    if dismissed is not None:
        note = f": {dismissed.note}" if dismissed.note else ""
        raise RippleProposalRefused(f"the user dismissed this on {dismissed.decided_at:%Y-%m-%d}{note}")
    if mine.filter(RippleProposal.status == OPEN).count() >= MAX_OPEN:
        raise RippleProposalRefused(f"{MAX_OPEN} proposals already wait for the user; propose more once they answer")

    prop = RippleProposal(user_id=owner, drop_point_id=row.id, kind=kind, proposal_key=key, change=change, why=why,
                          status=OPEN)
    db.add(prop)
    db.commit()
    return {"proposed": True, "proposal_id": prop.id,
            "reason": "waiting for the user to answer beside the piece on the RippleTrace page"}


# ── the owner's half ─────────────────────────────────────────────────────────────────────────────────────────────

def serialize(prop: RippleProposal) -> dict[str, Any]:
    return {"id": prop.id, "drop_point_id": prop.drop_point_id, "kind": prop.kind, "change": dict(prop.change or {}),
            "why": prop.why, "status": prop.status, "note": prop.note, "result": prop.result,
            "created_at": _iso(prop.created_at), "decided_at": _iso(prop.decided_at)}


def for_user(db: Session, user_id: Any) -> dict[str, Any]:
    owner = _uid(user_id)
    refresh(db, owner)
    rows = (db.query(RippleProposal).filter(RippleProposal.user_id == owner, RippleProposal.status == OPEN)
            .order_by(RippleProposal.created_at.asc()).all())
    return {"proposals": [serialize(r) for r in rows], "max_open": MAX_OPEN}


def _owned(db: Session, user_id: Any, proposal_id: str) -> RippleProposal:
    prop = db.query(RippleProposal).filter(RippleProposal.id == str(proposal_id),
                                           RippleProposal.user_id == _uid(user_id)).first()
    if prop is None:
        raise LookupError("no such proposal")
    return prop


def _create_task(db: Session, user_id: Any, name: str) -> dict:
    """The link's task, through the tasks domain's syscall (rippletrace imports nothing of tasks)."""
    from AINDY.kernel.syscall_dispatcher import SyscallContext, get_dispatcher

    ctx = SyscallContext(execution_unit_id=str(uuid.uuid4()), user_id=str(user_id), capabilities=["task.create"],
                         trace_id="", metadata={"_db": db})
    out = get_dispatcher().dispatch("sys.v1.task.create", {"name": name, "priority": "medium"}, ctx)
    if out.get("status") != "success":
        raise RippleProposalRefused(f"the task could not be made: {out.get('error')}")
    return out.get("data") or {}


def accept(db: Session, user_id: Any, proposal_id: str) -> dict[str, Any]:
    """Do what accepting means for its kind, and record what it did. Refused if it no longer applies."""
    from apps.rippletrace.services import citation_record
    from apps.rippletrace.services.share_drafts import queue_piece

    prop = _owned(db, user_id, proposal_id)
    if prop.status != OPEN:
        raise RippleProposalRefused(f"that proposal is already {prop.status}")
    if not _still_applies(db, prop):
        prop.status, prop.decided_at = STALE, _now()
        db.commit()
        raise RippleProposalRefused("this no longer applies: what it was about has changed")
    change = prop.change or {}
    if prop.kind == "link":
        name = f'Link "{_norm(change.get("from_title"))[:90]}" to "{_norm(change.get("to_title"))[:90]}": ' \
               f'{change.get("to_url") or ""}'
        made = _create_task(db, prop.user_id, name[:400])
        result = {"task_id": made.get("task_id"), "task_name": made.get("task_name") or name[:400]}
    elif prop.kind == "share_drafts":
        result = queue_piece(db, prop.user_id, prop.drop_point_id)
    else:
        row = db.query(DropPointDB).filter(DropPointDB.id == prop.drop_point_id).first()
        try:
            recorded = citation_record.record_citation(db, drop_point=row, url=change["url"], user_id=str(prop.user_id))
            result = {"verification": recorded.get("verification"), "note": recorded.get("note"),
                      "ping_id": recorded.get("ping_id")}
        except citation_record.NotACitation as exc:
            result = {"verification": "rejected", "message": str(exc)}
    prop = _owned(db, user_id, proposal_id)  # the steps above commit; read it again
    prop.status, prop.decided_at, prop.result = ACCEPTED, _now(), result
    db.commit()
    return serialize(prop)


def dismiss(db: Session, user_id: Any, proposal_id: str, note: str | None = None) -> dict[str, Any]:
    prop = _owned(db, user_id, proposal_id)
    if prop.status != OPEN:
        raise RippleProposalRefused(f"that proposal is already {prop.status}")
    prop.status, prop.decided_at = DISMISSED, _now()
    prop.note = _norm(note)[:NOTE_MAX] or None
    db.commit()
    return serialize(prop)


def waiting(db: Session, user_id: Any) -> dict[str, Any]:
    owner = _uid(user_id)
    if owner is None:
        return {"waiting": 0}
    refresh(db, owner)
    return {"waiting": db.query(RippleProposal).filter(RippleProposal.user_id == owner,
                                                       RippleProposal.status == OPEN).count()}


def for_planner(db: Session, owner) -> dict[str, list[dict]]:
    """What the agent is shown of its own RippleTrace proposals: open ones, and those dismissed in the last 90 days."""
    since = _now() - timedelta(days=DISMISSED_SHOWN_DAYS)
    rows = (db.query(RippleProposal).filter(RippleProposal.user_id == owner,
                                            RippleProposal.status.in_((OPEN, DISMISSED)))
            .order_by(RippleProposal.created_at.desc()).limit(20).all())

    def line(prop: RippleProposal) -> dict:
        c = prop.change or {}
        what = {"link": f"link {c.get('from_title')!r} to {c.get('to_title')!r}",
                "share_drafts": f"share drafts for {c.get('title')!r}",
                "citation": f"citation of {c.get('title')!r} at {c.get('url')}"}[prop.kind]
        return {"what": what, "note": prop.note}

    def recent(prop: RippleProposal) -> bool:
        at = prop.decided_at
        if at is not None and at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        return at is None or at >= since

    return {"open": [line(p) for p in rows if p.status == OPEN],
            "dismissed": [line(p) for p in rows if p.status == DISMISSED and recent(p)][:5]}
