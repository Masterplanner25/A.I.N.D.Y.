"""Rippletrace domain syscall handlers."""
from __future__ import annotations

import uuid

from AINDY.kernel.syscall_registry import SyscallContext, register_syscall


def _session_from_context(ctx: SyscallContext):
    from AINDY.db.database import SessionLocal

    external_db = ctx.metadata.get("_db") or ctx.metadata.get("db")
    if external_db is not None:
        return external_db, False
    return SessionLocal(), True


def _handle_rippletrace_list_pings(payload: dict, ctx: SyscallContext) -> dict:
    from apps.rippletrace.models import PingDB

    user_id = payload.get("user_id") or ctx.user_id
    limit = int(payload.get("limit") or 10)

    db, owns_session = _session_from_context(ctx)
    try:
        pings = (
            db.query(PingDB)
            .filter(PingDB.user_id == uuid.UUID(str(user_id)))
            .order_by(PingDB.date_detected.desc())
            .limit(limit)
            .all()
        )
        return {
            "pings": [
                {
                    "ping_type": ping.ping_type,
                    "source_platform": ping.source_platform,
                    "summary": ping.connection_summary,
                    "date_detected": ping.date_detected.isoformat() if ping.date_detected else None,
                }
                for ping in pings
            ]
        }
    finally:
        if owns_session:
            db.close()


def _handle_log_ripple_event(payload: dict, ctx: SyscallContext) -> dict:
    from apps.rippletrace.public import log_ripple_event as _log_ripple

    event_type = payload.get("event_type")
    user_id = payload.get("user_id") or ctx.user_id
    source = payload.get("source")
    data = payload.get("data") or {}

    if not event_type:
        raise ValueError("sys.v1.rippletrace.log_ripple_event requires 'event_type'")

    event = {
        "ping_type": event_type,
        "source_platform": source,
        **data,
    }

    db, owns_session = _session_from_context(ctx)
    try:
        result = _log_ripple(
            db=db,
            event=event,
            user_id=user_id,
        )
        return {"logged": True, "result": result}
    finally:
        if owns_session:
            db.close()


def _handle_ripple_performance_signals(payload: dict, ctx: SyscallContext) -> dict:
    from apps.rippletrace.services.ripple_performance_service import (
        get_ripple_performance_signals,
    )

    db, owns_session = _session_from_context(ctx)
    try:
        signals = get_ripple_performance_signals(
            db,
            user_id=payload.get("user_id") or ctx.user_id or None,
            limit=int(payload.get("limit", 3) or 3),
        )
        return {"signals": signals, "count": len(signals)}
    finally:
        if owns_session:
            db.close()


def _handle_ripple_goal_metric(payload: dict, ctx: SyscallContext) -> dict:
    from apps.rippletrace.services.ripple_performance_service import get_goal_metric

    db, owns_session = _session_from_context(ctx)
    try:
        return get_goal_metric(
            db,
            unit=str(payload.get("unit") or ""),
            user_id=payload.get("user_id") or ctx.user_id or None,
        )
    finally:
        if owns_session:
            db.close()


# ── Archive steps, for archive_published_work_v1.nd ──────────────────────────────────────
# One syscall per step of `content_archive.archive_step`, each for the run's own user (never a
# payload id). The payload may lower the batch (`limit`, at most `BATCH`). Their names are chosen so the capability the runtime infers for a .nd's sys()
# (`store_`/`update_`/`write_` → `rippletrace.write`) is the one each requires.


def _archive_step(step):
    def _handle(payload: dict, ctx: SyscallContext) -> dict:
        if not ctx.user_id:
            raise ValueError("an archive step needs the run's user")
        from apps.rippletrace.services.content_archive import BATCH

        limit = max(1, min(int(payload.get("limit") or BATCH), BATCH))
        db, owns_session = _session_from_context(ctx)
        try:
            return step(db, ctx.user_id, limit)
        finally:
            if owns_session:
                db.close()

    return _handle


def _reclean(db, user_id, limit) -> dict:
    from apps.rippletrace.services.content_archive import reclean_stored

    return {"recleaned": reclean_stored(db, user_id=user_id)}


def _fetch(db, user_id, limit) -> dict:
    from apps.rippletrace.services.content_archive import backfill_content

    return backfill_content(db, user_id=user_id, limit=limit)


def _collapse(db, user_id, limit) -> dict:
    from apps.rippletrace.services.content_archive import collapse_cross_posts

    return {"collapsed": collapse_cross_posts(db, user_id=user_id)}


def _remember(db, user_id, limit) -> dict:
    from apps.rippletrace.services.content_archive import remember_content

    return remember_content(db, user_id=user_id, limit=limit)


ARCHIVE_STEP_SYSCALLS = {
    "sys.v1.rippletrace.update_stored_text": (_reclean, "Re-clean stored text of the caller's published pieces."),
    "sys.v1.rippletrace.store_published_text": (_fetch, "Fetch and store the text of a batch of the caller's published pieces."),
    "sys.v1.rippletrace.update_cross_posts": (_collapse, "Keep one memory copy of each of the caller's cross-posted pieces."),
    "sys.v1.rippletrace.write_published_memory": (_remember, "Write memory for a batch of the caller's pieces whose text changed."),
}


#: Built once, at import: the registry refuses a second registration whose handler is a different
#: object, and every boot calls `register_rippletrace_syscall_handlers` again.
_ARCHIVE_STEP_HANDLERS = {name: _archive_step(step) for name, (step, _) in ARCHIVE_STEP_SYSCALLS.items()}


# ── Share drafts, for share_drafts_v1.nd ─────────────────────────────────────────────────
# One piece, named by the job, for the run's own user. `create_` makes the capability the runtime
# infers for a .nd's sys() `rippletrace.write`, the one this requires.


def _handle_create_share_drafts(payload: dict, ctx: SyscallContext) -> dict:
    if not ctx.user_id:
        raise ValueError("share drafts need the run's user")
    drop_point_id = str(payload.get("drop_point_id") or "").strip()
    if not drop_point_id:
        raise ValueError("sys.v1.rippletrace.create_share_drafts requires 'drop_point_id'")
    from apps.rippletrace.services.share_drafts import make_share_drafts

    db, owns_session = _session_from_context(ctx)
    try:
        return make_share_drafts(db, ctx.user_id, drop_point_id)
    finally:
        if owns_session:
            db.close()


def _handle_create_piece_answers(payload: dict, ctx: SyscallContext) -> dict:
    """Read one of the run user's pieces and store what it answers (ARTICLE_ANSWERS_SPEC B2).
    Acts as ctx.user_id; a payload user_id is never read."""
    if not ctx.user_id:
        raise ValueError("piece answers need the run's user")
    drop_point_id = str(payload.get("drop_point_id") or "").strip()
    if not drop_point_id:
        raise ValueError("sys.v1.rippletrace.create_piece_answers requires 'drop_point_id'")
    from apps.rippletrace.services.piece_answers import make_piece_answers

    db, owns_session = _session_from_context(ctx)
    try:
        return make_piece_answers(db, ctx.user_id, drop_point_id)
    finally:
        if owns_session:
            db.close()


def _handle_get_answered_pieces(payload: dict, ctx: SyscallContext) -> dict:
    """The run user's pieces with answers read from their current text (ARTICLE_ANSWERS_SPEC phase C).
    Read by masterplan's Resolution review as a call-time syscall. Acts as ctx.user_id only."""
    if not ctx.user_id:
        raise ValueError("answered pieces need the caller's user")
    from apps.rippletrace.services.piece_answers import answered_pieces

    db, owns_session = _session_from_context(ctx)
    try:
        return {"pieces": answered_pieces(db, ctx.user_id)}
    finally:
        if owns_session:
            db.close()


def _agent_call(fn_name: str, payload: dict, ctx: SyscallContext) -> dict:
    """One of the agent's RippleTrace tools (AGENT_DOMAIN_ACCESS_SPEC §11.2). Caller's pieces only."""
    from apps.rippletrace.services import ripple_proposals

    db, owns_session = _session_from_context(ctx)
    try:
        return getattr(ripple_proposals, fn_name)(db, ctx.user_id, dict(payload or {}))
    finally:
        if owns_session:
            db.close()


# Module-level, never built per call: the registry refuses a second registration with a different handler, and a
# fresh closure on each register() is a different handler.
def _handle_rippletrace_read_piece(payload: dict, ctx: SyscallContext) -> dict:
    return _agent_call("read_piece", payload, ctx)


def _handle_rippletrace_find_pieces(payload: dict, ctx: SyscallContext) -> dict:
    return _agent_call("find_pieces", payload, ctx)


def _handle_rippletrace_propose(payload: dict, ctx: SyscallContext) -> dict:
    return _agent_call("propose", payload, ctx)


def register_rippletrace_syscall_handlers() -> None:
    register_syscall(
        name="sys.v1.rippletrace.read_piece",
        handler=_handle_rippletrace_read_piece,
        capability="rippletrace.read",
        description="Read one of the caller's pieces as stored: text, answers, links to and from it, series, citations.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.find_pieces",
        handler=_handle_rippletrace_find_pieces,
        capability="rippletrace.read",
        description="Find the caller's pieces by series, Work, words, or those no other piece of theirs links to.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.propose",
        handler=_handle_rippletrace_propose,
        capability="rippletrace.propose",
        description="Propose a link, share drafts or a citation to check, for the owner to answer beside the piece.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.create_share_drafts",
        handler=_handle_create_share_drafts,
        capability="rippletrace.write",
        description="Write the share drafts (LinkedIn post, short post, meta description, series footer) for one of the caller's published pieces.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.get_answered_pieces",
        handler=_handle_get_answered_pieces,
        capability="rippletrace.read",
        description="List the caller's published pieces with what each answers, read from its current text.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.create_piece_answers",
        handler=_handle_create_piece_answers,
        capability="rippletrace.write",
        description="Read one of the caller's published pieces and store what questions it answers.",
        stable=False,
    )
    for name, (_, description) in ARCHIVE_STEP_SYSCALLS.items():
        register_syscall(
            name=name,
            handler=_ARCHIVE_STEP_HANDLERS[name],
            capability="rippletrace.write",
            description=description,
            stable=False,
        )
    register_syscall(
        name="sys.v1.rippletrace.log_ripple_event",
        handler=_handle_log_ripple_event,
        capability="rippletrace.write",
        description="Log a rippletrace event through the rippletrace domain.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.list_recent_pings",
        handler=_handle_rippletrace_list_pings,
        capability="rippletrace.read",
        description="List recent pings for a user.",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.get_performance_signals",
        handler=_handle_ripple_performance_signals,
        capability="rippletrace.read",
        description="Advisory signals about how published content is travelling (reach beyond your own audience).",
        stable=False,
    )
    register_syscall(
        name="sys.v1.rippletrace.get_goal_metric",
        handler=_handle_ripple_goal_metric,
        capability="rippletrace.read",
        description="Cumulative rippletrace counters for MasterPlan goal attainment (playbooks).",
        stable=False,
    )
