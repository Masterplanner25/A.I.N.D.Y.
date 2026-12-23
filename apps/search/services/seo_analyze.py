"""`seo.analyze`: the owner's own analysis of a text, for the agent (AGENT_DOMAIN_ACCESS_SPEC §4.2, phase B).

It wraps the services the AI SEO page already uses, on a saved draft (by name or id) or on any text a run has:
- **structure** (free, no model call): the skeleton, repeated openings, repetition, and the shape the draft's series
  shares (`structure.structure_with_series`);
- **own_links** (one embedding): which of the owner's published pieces the text links to, relevant ones it does not,
  and its other links (`own_piece_links`);
- **answers** (one gpt-5.5 call, 25 to 50 s): the questions it answers and the ones it raises (`article_answers`);
- **claims** (one gpt-5.5 call, 25 to 50 s): what it claims and what each claim leans on (`article_claims`).

The free two run by default. A paid part runs only when asked, and at most one per call: an agent tool step has about
120 s, and two model calls can take 100. A paid part is paid like the page's (FR-59), and asked first (`can_pay`), so a
user without a key gets a sentence for that part, not a failed step. Nothing is stored: the draft's analysis history
is the owner's, and the agent's reading lives in its run.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

FREE_PARTS = ("structure", "own_links")
PAID_PARTS = ("answers", "claims")
PARTS = FREE_PARTS + PAID_PARTS
TEXT_MAX = 60_000
MIN_TEXT = 40
OWN_LINKS_LIMIT = 8
LIST_CAP = 20
STR_CAP = 600


def _parts(raw: Any) -> list[str]:
    if raw is None or raw == "" or raw == []:
        return list(FREE_PARTS)
    items = raw if isinstance(raw, (list, tuple)) else str(raw).replace(";", ",").split(",")
    seen: list[str] = []
    for item in items:
        name = str(item or "").strip().lower()
        if name and name not in seen:
            seen.append(name)
    return seen


def _trim(value: Any, depth: int = 0) -> Any:
    """Keep a reading prompt-sized: long strings cut, long lists capped, nothing reshaped."""
    if isinstance(value, str):
        return value if len(value) <= STR_CAP else value[:STR_CAP] + "…"
    if isinstance(value, list):
        return [_trim(v, depth + 1) for v in value[:LIST_CAP]]
    if isinstance(value, dict):
        return {k: _trim(v, depth + 1) for k, v in value.items()}
    return value


def _own_links(db: Session, user_id: Any, text: str, title: str | None, exclude_url: str | None) -> dict:
    from apps.rippletrace.public import own_piece_links

    found = own_piece_links(db, user_id=user_id, text=text, title=title, exclude_url=exclude_url,
                            missing_limit=OWN_LINKS_LIMIT)

    def url(piece: dict) -> str | None:
        return next((c.get("url") for c in piece.get("copies") or [] if c.get("url")), None)

    return {
        "linked": [{"title": p.get("title"), "url": url(p)} for p in found.get("linked") or []],
        "missing": [{"title": p.get("title"), "url": url(p), "similarity": p.get("similarity"),
                     "passage": p.get("passage")} for p in found.get("missing") or []],
        "other_links": (found.get("other_links") or [])[:LIST_CAP],
        "pieces_known": found.get("pieces_known"),
        "reason": found.get("reason"),
    }


def analyze(db: Session, user_id: Any, args: dict) -> dict[str, Any]:
    from apps._shared.provider_keys import can_pay
    from apps.search.services.seo_proposals import _find_draft, _uid

    args = dict(args or {})
    empty = {"found": False, "draft": None, "structure": None, "own_links": None, "answers": None, "claims": None,
             "refused": []}
    parts = _parts(args.get("parts"))
    unknown = [p for p in parts if p not in PARTS]
    if unknown:
        raise ValueError(f"unknown part(s) {', '.join(unknown)}: parts are {', '.join(PARTS)}")
    paid = [p for p in parts if p in PAID_PARTS]
    if len(paid) > 1:
        raise ValueError("ask for one paid part (answers or claims) per call: each is a model call of up to 50 s")

    ref = args.get("draft") or args.get("draft_id")
    draft_info = None
    exclude_url = None
    if ref:
        draft = _find_draft(db, _uid(user_id), ref)
        if draft is None:
            return empty
        text, title = draft.content or "", (draft.title or None)
        exclude_url = draft.published_url or None
        draft_info = {"id": draft.id, "name": draft.name, "title": draft.title or ""}
    else:
        text, title = str(args.get("text") or ""), (str(args.get("title") or "").strip() or None)
    text = text.strip()
    if len(text) < MIN_TEXT:
        raise ValueError("seo.analyze needs a saved draft (draft) or a text of some length (text)")
    truncated = len(text) > TEXT_MAX
    text = text[:TEXT_MAX]

    out = dict(empty, found=True, draft=draft_info)
    refused: list[dict] = []
    if "structure" in parts:
        from apps.search.services.structure import structure_with_series

        out["structure"] = _trim(structure_with_series(text, title=title, series=args.get("series") or None,
                                                       user_id=user_id, db=db))
    if "own_links" in parts:
        out["own_links"] = _trim(_own_links(db, user_id, text, title, exclude_url))
    for part in paid:
        if not can_pay(user_id, "openai", db=db):
            refused.append({"part": part, "reason": "no OpenAI key to pay with: the user can add one in Settings"})
            continue
        if part == "answers":
            from apps.rippletrace.public import article_answers

            out["answers"] = _trim(article_answers(text, title=title, user_id=user_id, db=db))
        else:
            from apps.search.services.article_claims import article_claims

            out["claims"] = _trim(article_claims(text, title=title, user_id=user_id, db=db))
    if truncated:
        refused.append({"part": "text", "reason": f"only the first {TEXT_MAX} characters were analysed"})
    out["refused"] = refused
    return out
