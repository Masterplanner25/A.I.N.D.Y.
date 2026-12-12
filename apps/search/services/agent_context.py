"""What the agent's planner is told about the owner's SEO drafts (AGENT_DOMAIN_ACCESS_SPEC §4.1, phase A).

The most recent saved drafts, each with what it is, whether it is published, when it was last analysed (and
whether it changed since), and the one finding from that analysis that most needs work: the first `warn`
suggestion, else the first one. Read-only over `seo_drafts` and `seo_draft_analyses`, the caller's own only, no
new analysis and no paid call. Registered as the job `search.seo_planning_context`.
"""
from __future__ import annotations

from datetime import timezone
from typing import Any

from sqlalchemy.orm import Session

from apps._shared.context_block import clip, fit_lines

BLOCK_CAP = 800  # characters (decision 1)
MAX_DRAFTS = 6


def planning_summary(*, user_id: Any, db: Session) -> dict[str, Any] | None:
    """The recent drafts and their rendered block, or None when the caller has none."""
    from AINDY.platform_layer.user_ids import parse_user_id

    from apps.search.models.seo_draft import SeoDraft, SeoDraftAnalysis

    uid = parse_user_id(user_id)
    if uid is None:
        return None
    rows = (
        db.query(SeoDraft).filter(SeoDraft.user_id == uid)
        .order_by(SeoDraft.updated_at.desc().nullslast(), SeoDraft.created_at.desc())
        .all()
    )
    if not rows:
        return None

    drafts = []
    for draft in rows[:MAX_DRAFTS]:
        latest = (
            db.query(SeoDraftAnalysis).filter(SeoDraftAnalysis.draft_id == draft.id)
            .order_by(SeoDraftAnalysis.created_at.desc()).first()
        )
        drafts.append({
            "name": draft.name,
            "title": draft.title or "",
            "published": bool(draft.published_url),
            "words": (latest.word_count if latest is not None else None) or len((draft.content or "").split()),
            "analysed": latest.created_at.date().isoformat() if latest is not None and latest.created_at else None,
            "changed_since": bool(latest is not None and latest.created_at and draft.updated_at
                                  and _utc(draft.updated_at) > _utc(latest.created_at)),
            "finding": _finding(latest.result if latest is not None else None),
        })
    summary = {"total": len(rows), "drafts": drafts}
    summary["block"] = render_block(summary)
    return summary


def _utc(value):
    return value if value.tzinfo is not None else value.replace(tzinfo=timezone.utc)


def _finding(result: dict | None) -> str | None:
    suggestions = [s for s in (result or {}).get("suggestions") or [] if isinstance(s, dict) and s.get("issue")]
    if not suggestions:
        return None
    worst = next((s for s in suggestions if s.get("severity") == "warn"), suggestions[0])
    return str(worst["issue"])


def render_block(summary: dict[str, Any]) -> str:
    shown = len(summary["drafts"])
    head = (f"## The user's SEO drafts (unpublished writing, newest first): {summary['total']}"
            + (f", the {shown} most recent shown" if summary["total"] > shown else ""))
    lines = [head]
    for d in summary["drafts"]:
        state = "published" if d["published"] else "draft"
        when = (f"analysed {d['analysed']}" + (", edited since" if d["changed_since"] else "")) if d["analysed"] \
            else "never analysed"
        line = f"- {clip(d['name'], 60)}"
        if d["title"] and d["title"] != d["name"]:
            line += f" (title: {clip(d['title'], 60)})"
        line += f": {state}, {d['words']} words, {when}"
        if d["finding"]:
            line += f"; needs: {clip(d['finding'], 80)}"
        lines.append(line)
    return fit_lines(lines, BLOCK_CAP)
