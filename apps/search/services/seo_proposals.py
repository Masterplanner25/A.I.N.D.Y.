"""The agent's edits to the owner's SEO drafts (AGENT_DOMAIN_ACCESS_SPEC §11.1, phase C; decisions taken 2026-12-22).

The agent reads a draft (`seo.read_draft`: its text, its latest stored analysis, the owner's pieces it already links
to; no new analysis and no paid call) and proposes one edit at a time with why (`seo.propose`):
- **a title:** a new title for the draft;
- **an own link:** a phrase in the draft to link to one of the owner's published pieces. Authority, in the owner's
  definition, is links to their own relevant pieces; the target must be one of them, named by title or address.

Nothing changes until the owner accepts it beside the draft. Accepting applies it to the saved draft (decision 5): the
title is set, or the phrase becomes a markdown link to the piece, and what it replaced is kept on the proposal. A
section of prose is not a kind (decision 3): the writing before publication is the author's.

As the plan's proposals: a dismissed one is not made again, an open one goes stale when what it is about changes
(the draft is published, its title moved, the phrase is no longer there once, the piece is already linked), and at
most three wait per draft (decision 6).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.orm import Session

from apps.search.models.seo_draft import SeoDraft, SeoDraftAnalysis, SeoProposal

MAX_OPEN_PER_DRAFT = 3
WHY_MAX = 600
NOTE_MAX = 600
TITLE_MAX = 500
PHRASE_MIN, PHRASE_MAX = 3, 160
READ_CHARS = 20000
DISMISSED_SHOWN_DAYS = 90
OPEN, ACCEPTED, DISMISSED, STALE = "open", "accepted", "dismissed", "stale"


class SeoProposalRefused(ValueError):
    pass


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _norm(text: Any) -> str:
    return " ".join(str(text or "").split())


def _uid(user_id: Any):
    from AINDY.platform_layer.user_ids import parse_user_id

    return parse_user_id(user_id)


def _find_draft(db: Session, uid, ref: Any) -> SeoDraft | None:
    """A draft of the caller's, named by id or by name (the agent's prompt shows names)."""
    ref = _norm(ref)
    if not ref or uid is None:
        return None
    mine = db.query(SeoDraft).filter(SeoDraft.user_id == uid)
    return mine.filter(SeoDraft.id == ref).first() or next(
        (d for d in mine.all() if _norm(d.name).lower() == ref.lower()), None)


def _link(phrase: str, url: str) -> str:
    return f"[{phrase}]({url})"


def serialize(row: SeoProposal) -> dict[str, Any]:
    return {
        "id": row.id, "draft_id": row.draft_id, "kind": row.kind, "change": dict(row.change or {}), "why": row.why,
        "status": row.status, "note": row.note, "replaced": row.replaced,
        "created_at": row.created_at.isoformat() if row.created_at else None,
        "decided_at": row.decided_at.isoformat() if row.decided_at else None,
    }


# ── what the agent reads ─────────────────────────────────────────────────────────────────────────────────────────

def read_draft(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    """`seo.read_draft`: the draft as saved, its latest stored analysis's findings, and which of the owner's pieces it
    already links to. Stored readings only: nothing is analysed and nothing paid is called."""
    from apps.rippletrace.public import own_pieces_linked

    draft = _find_draft(db, _uid(user_id), args.get("draft") or args.get("draft_id"))
    if draft is None:
        return {"found": False, "draft": None}
    latest = (db.query(SeoDraftAnalysis).filter(SeoDraftAnalysis.draft_id == draft.id)
              .order_by(SeoDraftAnalysis.created_at.desc()).first())
    findings = [{"issue": s.get("issue"), "suggestion": s.get("suggestion"), "severity": s.get("severity")}
                for s in ((latest.result or {}).get("suggestions") or [] if latest is not None else [])
                if isinstance(s, dict) and s.get("issue")][:8]
    content = draft.content or ""
    links = own_pieces_linked(db, user_id=draft.user_id, text=content)
    return {
        "found": True,
        "draft": {
            "id": draft.id, "name": draft.name, "title": draft.title or "",
            "text": content[:READ_CHARS], "truncated": len(content) > READ_CHARS,
            "target_keywords": list(draft.target_keywords or []), "published": bool(draft.published_url),
            "analysed": latest.created_at.isoformat() if latest is not None and latest.created_at else None,
            "findings": findings,
            "links_to_own_pieces": [p["title"] for p in links["linked"]],
            "other_links": links["other_links"][:20],
        },
    }


# ── staleness ────────────────────────────────────────────────────────────────────────────────────────────────────

def _still_applies(db: Session, draft: SeoDraft | None, row: SeoProposal) -> bool:
    if draft is None or draft.published_url:
        return False
    change = row.change or {}
    if row.kind == "title":
        return (draft.title or "") == (change.get("before") or "") and (draft.title or "") != change.get("title")
    phrase, url = change.get("phrase") or "", change.get("url") or ""
    content = draft.content or ""
    if content.count(phrase) != 1:
        return False
    from apps.rippletrace.public import own_pieces_linked

    linked = {p["key"] for p in own_pieces_linked(db, user_id=draft.user_id, text=content)["linked"]}
    return change.get("piece_key") not in linked and url not in content


def refresh(db: Session, draft: SeoDraft) -> None:
    rows = db.query(SeoProposal).filter(SeoProposal.draft_id == draft.id, SeoProposal.status == OPEN).all()
    changed = False
    for row in rows:
        if not _still_applies(db, draft, row):
            row.status, row.decided_at = STALE, _now()
            changed = True
    if changed:
        db.commit()


# ── the agent's half ─────────────────────────────────────────────────────────────────────────────────────────────

def propose(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    """Store one proposal, or say why not. A refusal is a reason the run reads, never an error."""
    try:
        return _propose(db, user_id, dict(args or {}))
    except SeoProposalRefused as exc:
        return {"proposed": False, "proposal_id": None, "reason": str(exc)}


def _propose(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    from apps.rippletrace.public import own_pieces_linked, resolve_own_piece

    uid = _uid(user_id)
    draft = _find_draft(db, uid, args.get("draft") or args.get("draft_id"))
    if draft is None:
        raise SeoProposalRefused("no such draft; use a draft's name or id from the list")
    if draft.published_url:
        raise SeoProposalRefused(f"{draft.name!r} is published; proposals are for drafts")
    refresh(db, draft)
    kind = _norm(args.get("kind")).lower()
    why = _norm(args.get("why"))[:WHY_MAX]
    if kind not in ("title", "own_link"):
        raise SeoProposalRefused("kind is title or own_link")
    if not why:
        raise SeoProposalRefused("say why, in a sentence or two: the user decides from it")

    if kind == "title":
        title = _norm(args.get("title"))[:TITLE_MAX]
        if not title:
            raise SeoProposalRefused("a title proposal needs the new title")
        if title == (draft.title or ""):
            raise SeoProposalRefused("that is already the draft's title")
        change = {"title": title, "before": draft.title or ""}
        key = f"title:{title.lower()}"
    else:
        phrase = str(args.get("phrase") or "").strip()
        if not (PHRASE_MIN <= len(phrase) <= PHRASE_MAX):
            raise SeoProposalRefused(f"the phrase to link is {PHRASE_MIN} to {PHRASE_MAX} characters of the draft")
        count = (draft.content or "").count(phrase)
        if count != 1:
            raise SeoProposalRefused("the phrase must appear exactly once in the draft, as written"
                                     + ("" if count else ": it does not appear"))
        piece = resolve_own_piece(db, user_id=draft.user_id, ref=str(args.get("piece") or ""))
        if piece is None:
            raise SeoProposalRefused("the piece must be one of the user's published pieces, by title or address")
        if draft.title and _norm(draft.title).lower() == _norm(piece["title"]).lower():
            raise SeoProposalRefused("that piece is this draft")
        linked = {p["key"] for p in own_pieces_linked(db, user_id=draft.user_id, text=draft.content or "")["linked"]}
        if piece["key"] in linked:
            raise SeoProposalRefused(f"the draft already links to {piece['title']!r}")
        change = {"phrase": phrase, "piece_title": piece["title"], "piece_key": piece["key"], "url": piece["url"]}
        key = f"link:{piece['key']}"

    mine = db.query(SeoProposal).filter(SeoProposal.draft_id == draft.id)
    same = mine.filter(SeoProposal.proposal_key == key, SeoProposal.status == OPEN).first()
    if same is not None:
        return {"proposed": False, "proposal_id": same.id, "reason": "already proposed; it is waiting for the user"}
    dismissed = (mine.filter(SeoProposal.proposal_key == key, SeoProposal.status == DISMISSED)
                 .order_by(SeoProposal.decided_at.desc()).first())
    if dismissed is not None:
        note = f": {dismissed.note}" if dismissed.note else ""
        raise SeoProposalRefused(f"the user dismissed this on {dismissed.decided_at:%Y-%m-%d}{note}")
    if mine.filter(SeoProposal.status == OPEN).count() >= MAX_OPEN_PER_DRAFT:
        raise SeoProposalRefused(f"{MAX_OPEN_PER_DRAFT} proposals already wait on this draft; propose more once the "
                                 "user answers")

    row = SeoProposal(draft_id=draft.id, user_id=draft.user_id, kind=kind, proposal_key=key, change=change, why=why,
                      status=OPEN)
    db.add(row)
    db.commit()
    return {"proposed": True, "proposal_id": row.id, "reason": "waiting for the user to answer beside the draft"}


# ── the owner's half ─────────────────────────────────────────────────────────────────────────────────────────────

def _owned(db: Session, user_id: Any, proposal_id: str) -> tuple[SeoProposal, SeoDraft | None]:
    row = db.query(SeoProposal).filter(SeoProposal.id == str(proposal_id), SeoProposal.user_id == _uid(user_id)).first()
    if row is None:
        raise LookupError("no such proposal")
    return row, db.query(SeoDraft).filter(SeoDraft.id == row.draft_id).first()


def for_draft(db: Session, user_id: Any, draft_id: str) -> dict[str, Any] | None:
    draft = _find_draft(db, _uid(user_id), draft_id)
    if draft is None:
        return None
    refresh(db, draft)
    rows = (db.query(SeoProposal).filter(SeoProposal.draft_id == draft.id, SeoProposal.status == OPEN)
            .order_by(SeoProposal.created_at.asc()).all())
    return {"draft_id": draft.id, "proposals": [serialize(r) for r in rows], "max_open": MAX_OPEN_PER_DRAFT}


def accept(db: Session, user_id: Any, proposal_id: str) -> dict[str, Any]:
    """Apply it to the saved draft, keeping what it replaced. Refused if it no longer applies (it goes stale)."""
    row, draft = _owned(db, user_id, proposal_id)
    if row.status != OPEN:
        raise SeoProposalRefused(f"that proposal is already {row.status}")
    if not _still_applies(db, draft, row):
        row.status, row.decided_at = STALE, _now()
        db.commit()
        raise SeoProposalRefused("the draft changed since this was proposed, so it no longer applies")
    change = row.change or {}
    if row.kind == "title":
        row.replaced = draft.title or ""
        draft.title = change["title"]
    else:
        row.replaced = change["phrase"]
        draft.content = (draft.content or "").replace(change["phrase"], _link(change["phrase"], change["url"]), 1)
    draft.updated_at = _now()
    row.status, row.decided_at = ACCEPTED, _now()
    db.commit()
    return {"proposal": serialize(row), "draft": {"id": draft.id, "title": draft.title or "",
                                                  "content": draft.content or ""}}


def dismiss(db: Session, user_id: Any, proposal_id: str, note: str | None = None) -> dict[str, Any]:
    row, _draft = _owned(db, user_id, proposal_id)
    if row.status != OPEN:
        raise SeoProposalRefused(f"that proposal is already {row.status}")
    row.status, row.decided_at = DISMISSED, _now()
    row.note = _norm(note)[:NOTE_MAX] or None
    db.commit()
    return serialize(row)


def waiting(db: Session, user_id: Any) -> dict[str, Any]:
    """How many wait across the caller's unpublished drafts: the Collaborator's count."""
    uid = _uid(user_id)
    if uid is None:
        return {"waiting": 0}
    drafts = db.query(SeoDraft).filter(SeoDraft.user_id == uid,
                                       SeoDraft.id.in_(db.query(SeoProposal.draft_id).filter(
                                           SeoProposal.user_id == uid, SeoProposal.status == OPEN))).all()
    for draft in drafts:
        refresh(db, draft)
    return {"waiting": db.query(SeoProposal).filter(SeoProposal.user_id == uid, SeoProposal.status == OPEN).count()}


def for_planner(db: Session, user_id: Any) -> dict[str, list[dict]]:
    """What the agent is shown of its own SEO proposals: open ones, and those dismissed in the last 90 days."""
    uid = _uid(user_id)
    if uid is None:
        return {"open": [], "dismissed": []}
    since = _now() - timedelta(days=DISMISSED_SHOWN_DAYS)
    rows = (db.query(SeoProposal, SeoDraft.name).join(SeoDraft, SeoDraft.id == SeoProposal.draft_id)
            .filter(SeoProposal.user_id == uid, SeoProposal.status.in_((OPEN, DISMISSED)))
            .order_by(SeoProposal.created_at.desc()).limit(20).all())

    def line(row: SeoProposal, name: str) -> dict:
        c = row.change or {}
        what = f"title {c.get('title')!r}" if row.kind == "title" else f"link {c.get('phrase')!r} to {c.get('piece_title')!r}"
        return {"draft": name, "what": what, "note": row.note}

    def recent(row: SeoProposal) -> bool:
        at = row.decided_at
        if at is not None and at.tzinfo is None:
            at = at.replace(tzinfo=timezone.utc)
        return at is None or at >= since

    return {"open": [line(r, n) for r, n in rows if r.status == OPEN],
            "dismissed": [line(r, n) for r, n in rows if r.status == DISMISSED and recent(r)][:5]}
