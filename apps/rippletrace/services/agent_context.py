"""What the agent's planner is told about the owner's published pieces (AGENT_DOMAIN_ACCESS_SPEC §5.1, phase A).

A summary, not the pieces: how many, by series, and the gaps the owner's authority definition cares about
(links to your own relevant pieces): pieces nothing of yours links to, and in each series how often a piece links
the one before and how often the one before was updated to link it (the *What's Next?* footer). Links resolve
through `link_resolver`, so a link to a copy never stored (the LinkedIn articles) still counts. Read-only over `drop_points`, the caller's own only, no paid
call. Registered as the job `rippletrace.planning_context`, so the agent imports nothing of ours.

Pieces are grouped by series; a series names its Work when the owner tied one to it (`works.container_id`, read
through masterplan's `masterplan.works_by_container` job).
"""
from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from apps._shared.context_block import clip, fit_lines

BLOCK_CAP = 1200  # characters (decision 1)
ORPHAN_TITLES = 4


def planning_summary(*, user_id: Any, db: Session) -> dict[str, Any] | None:
    """The summary and its rendered block, or None when the caller has no pieces."""
    from apps.rippletrace.drop import DropPointDB
    from apps.rippletrace.services.piece_links import _confirmed_series, _pieces, _resolver, _targets, _uid
    from apps.rippletrace.services.share_drafts import MADE

    owner = _uid(user_id)
    pieces = _pieces(db, owner)
    if not pieces:
        return None

    resolver = _resolver(pieces)
    links_to = {key: _targets(piece, resolver)[0] for key, piece in pieces.items()}
    inbound = {key: 0 for key in pieces}
    for targets in links_to.values():
        for target in targets:
            inbound[target] = inbound.get(target, 0) + 1

    dated = sorted((p for p in pieces.values() if p["date"] is not None), key=lambda p: p["date"])
    # An orphan: none of the owner's pieces whose links are known links to it (`links_unknown` says how many are not).
    orphans = [p for p in reversed(dated) if inbound.get(p["key"], 0) == 0]
    unread = sum(1 for p in pieces.values() if p["unread"])

    works = _works_by_series(db, owner)
    series = []
    for normalized, name in sorted(_confirmed_series(db, owner).items(), key=lambda kv: kv[1].lower()):
        members = [p for p in dated if normalized in p["entities"]]
        if not members:
            continue
        pairs = list(zip(members, members[1:]))
        # Both directions (2026-12-20): the owner's footers link back to every earlier piece ("catch up on the
        # series"), while the What's Next update (the earlier piece linking the new one) is a practice not
        # started yet. Counting only the forward link read a well-linked series as 100% unlinked.
        unlinked = sum(1 for prev, nxt in pairs if nxt["key"] not in links_to[prev["key"]])
        links_previous = sum(1 for prev, nxt in pairs if prev["key"] in links_to[nxt["key"]])
        series.append({"name": name, "pieces": len(members), "latest": members[-1]["date"].date().isoformat(),
                       "links_previous": links_previous, "next_not_linked": unlinked,
                       "works": works.get(normalized, [])})

    share_made = (db.query(DropPointDB.id).filter(DropPointDB.user_id == owner, DropPointDB.share_drafts == MADE)
                  .count())

    summary = {
        "pieces": len(pieces),
        "first": dated[0]["date"].date().isoformat() if dated else None,
        "latest": {"title": dated[-1]["title"], "date": dated[-1]["date"].date().isoformat()} if dated else None,
        "series": series,
        "orphans": len(orphans),
        "orphan_titles": [p["title"] for p in orphans[:ORPHAN_TITLES]],
        "links_unknown": unread,
        "share_drafts_made": share_made,
        "proposals": _proposals(db, owner),
    }
    summary["block"] = render_block(summary)
    return summary


def _proposals(db: Session, owner) -> dict[str, list[dict]]:
    """AGENT_DOMAIN_ACCESS_SPEC §11.2: what the agent already proposed, so it does not repeat itself."""
    try:
        from apps.rippletrace.services.ripple_proposals import for_planner

        return for_planner(db, owner)
    except Exception:  # the block still renders without them
        return {"open": [], "dismissed": []}


def _works_by_series(db: Session, owner) -> dict[str, list[str]]:
    """Normalised series name → the owner's Works tied to it. Best-effort: without masterplan, no Work names."""
    from AINDY.platform_layer.registry import get_job

    from apps.rippletrace.container import CONTAINER_CONFIRMED, ContainerDB
    from apps.rippletrace.services.container_service import _normalize

    job = get_job("masterplan.works_by_container")
    if job is None:
        return {}
    try:
        by_container = job(user_id=owner, db=db) or {}
    except Exception:
        return {}
    names = {c.id: c.name for c in db.query(ContainerDB.id, ContainerDB.name)
             .filter(ContainerDB.user_id == owner, ContainerDB.status == CONTAINER_CONFIRMED).all()}
    return {_normalize(names[cid]): list(works) for cid, works in by_container.items() if names.get(cid)}


def render_block(summary: dict[str, Any]) -> str:
    latest = summary.get("latest")
    head = (f"## The user's published pieces (RippleTrace): {summary['pieces']} pieces"
            + (f", {summary['first']} to {latest['date']}; latest: {clip(latest['title'], 90)}" if latest else ""))
    lines = [head]
    if summary.get("orphans"):
        titles = "; ".join(clip(t, 70) for t in summary.get("orphan_titles") or [])
        lines.append(f"- {summary['orphans']} pieces have no link from any other piece of theirs (authority gap)"
                     + (f". Most recent: {titles}" if titles else ""))
    linked = [s for s in summary.get("series") or [] if s["pieces"] > 1]
    if linked:
        lines.append("- Links between neighbours in a series, of the pairs: a piece links the one before / "
                     "the one before was updated to link it (the What's Next footer): "
                     + "; ".join(f"{s['name']} {s['links_previous']} / {s['pieces'] - 1 - s['next_not_linked']}"
                                 f" of {s['pieces'] - 1}" for s in linked))
    if summary.get("links_unknown"):
        lines.append(f"- {summary['links_unknown']} pieces have copies whose links were never read, so the gaps above "
                     "may be fewer")
    if summary.get("share_drafts_made"):
        lines.append(f"- Share drafts have been written for {summary['share_drafts_made']} pieces")
    series = summary.get("series") or []
    if series:
        lines.append("Series:")
        for s in series:
            work = f"; Work: {', '.join(s['works'])}" if s.get("works") else ""
            lines.append(f"- {s['name']} ({s['pieces']} pieces, latest {s['latest']}{work})")
    proposals = summary.get("proposals") or {}
    if proposals.get("open"):
        lines.append("Your RippleTrace proposals waiting for the user (rippletrace.propose; do not propose them again):")
        lines += [f"- {clip(p['what'], 140)}" for p in proposals["open"]]
    if proposals.get("dismissed"):
        lines.append("RippleTrace proposals the user dismissed (do not propose them again):")
        lines += [f"- {clip(p['what'], 120)}" + (f"; said: {clip(p['note'], 60)}" if p.get("note") else "")
                  for p in proposals["dismissed"]]
    return fit_lines(lines, BLOCK_CAP)
