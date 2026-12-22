from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from uuid import UUID

from AINDY.core.execution_helper import execute_with_pipeline
from apps._shared.serialization import materialized

from AINDY.db.database import get_db
from AINDY.platform_layer.rate_limiter import limiter

from apps.rippletrace.models import DropPointDB
from apps.rippletrace.services import container_service
from apps.rippletrace.services import content_ingest
from apps.rippletrace.services import citation_record
from apps.rippletrace.services import ripple_detection
from apps.rippletrace.services import rippletrace_services
from apps.rippletrace.services.content_fetch import ContentFetchError
from apps.rippletrace.services.mention_search import MentionSearchUnavailable
from AINDY.services.auth_service import get_current_user, require_admin_principal
from apps.rippletrace.services import causal_engine
from apps.rippletrace.services import learning_engine
from apps.rippletrace.services import narrative_engine
from apps.rippletrace.services import playbook_engine
from apps.rippletrace.services import prediction_engine
from apps.rippletrace.services import recommendation_engine
from apps.rippletrace.services import strategy_engine
from apps.rippletrace.services import rippletrace_service
from apps.rippletrace.services.rippletrace_service import (
    build_trace_graph,
    calculate_ripple_span,
    detect_root_event,
    detect_terminal_events,
    generate_trace_insights,
)


router = APIRouter(
    prefix="/rippletrace",
    tags=["RippleTrace"],
    dependencies=[Depends(get_current_user)],
)


def uuid_or_none(value):
    """Ownership filters compare against a UUID column; a malformed id must not 500."""
    try:
        return UUID(str(value))
    except (TypeError, ValueError):
        return None


def _require_own_drop_point(db: Session, drop_point_id: str, current_user: dict) -> None:
    """Another user's drop point reads as not found. Run this inside the handler, so the 404 survives."""
    from apps.rippletrace.models import DropPointDB

    owned = (
        db.query(DropPointDB.id)
        .filter(DropPointDB.id == drop_point_id, DropPointDB.user_id == uuid_or_none(current_user["sub"]))
        .first()
    )
    if owned is None:
        raise HTTPException(
            status_code=404,
            detail={"error": "drop_point_not_found", "message": "Drop point not found"},
        )


def _require_own_event(db: Session, event_id: UUID, current_user: dict) -> None:
    if not rippletrace_service.user_owns_event(db, event_id, str(current_user["sub"])):
        raise HTTPException(
            status_code=404,
            detail={"error": "event_not_found", "message": "Event not found"},
        )


# === Schemas ===
# `id` is accepted for old clients and ignored: the server makes every id. Ingestion's ids are
# deterministic (sha256 of user and URL; of drop point and URL for a ping), so a caller who could
# choose an id could create someone else's future row first.
class DropPoint(BaseModel):
    id: Optional[str] = None
    title: str
    platform: str
    url: Optional[str] = None
    date_dropped: Optional[datetime] = None
    core_themes: List[str]
    tagged_entities: List[str]
    intent: str


class Ping(BaseModel):
    id: Optional[str] = None
    drop_point_id: str
    ping_type: str
    source_platform: str
    date_detected: Optional[datetime] = None
    connection_summary: Optional[str] = None
    external_url: Optional[str] = None
    reaction_notes: Optional[str] = None
    strength: Optional[float] = Field(1.0, ge=0.0)


class IngestUrlRequest(BaseModel):
    """A URL the user published. Whether it is a page or a feed is detected, not asked."""

    url: str = Field(..., min_length=1, max_length=2048)


class ContentSourceUpdate(BaseModel):
    active: bool


class CitationRecord(BaseModel):
    """A page the author found citing one of their drop points. Verified before it counts."""
    url: str = Field(..., min_length=1, max_length=2048)


class RippleEvent(BaseModel):
    ping_type: str
    source_platform: Optional[str] = "AINDY"
    summary: Optional[str] = None
    url: Optional[str] = None
    notes: Optional[str] = None
    drop_point_id: Optional[str] = "bridge"


# === ROUTES ===

@router.post("/drop_point")
@limiter.limit("30/minute")
async def create_drop_point(
    request: Request,
    dp: DropPoint,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return rippletrace_services.add_drop_point(
            db, dp, user_id=str(current_user["sub"])
        )

    result = await execute_with_pipeline(
        request, "rippletrace_create_drop_point", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/ping")
@limiter.limit("30/minute")
async def create_ping(
    request: Request,
    pg: Ping,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return rippletrace_services.add_ping(
            db, pg, user_id=str(current_user["sub"])
        )

    result = await execute_with_pipeline(
        request, "rippletrace_create_ping", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/ripples/{drop_point_id}")
@limiter.limit("60/minute")
async def get_ripples(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return rippletrace_services.get_ripples(
            db, drop_point_id, user_id=str(current_user["sub"])
        )

    return await execute_with_pipeline(
        request, "rippletrace_get_ripples", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/drop_points")
@limiter.limit("60/minute")
async def all_drop_points(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return rippletrace_services.get_all_drop_points(
            db, user_id=str(current_user["sub"])
        )

    return await execute_with_pipeline(
        request, "rippletrace_all_drop_points", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/pings")
@limiter.limit("60/minute")
async def all_pings(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return rippletrace_services.get_all_pings(
            db, user_id=str(current_user["sub"])
        )

    return await execute_with_pipeline(
        request, "rippletrace_all_pings", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/recent")
@limiter.limit("60/minute")
async def recent_ripples(
    request: Request,
    limit: int = 10,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return rippletrace_services.get_recent_ripples(
            db, limit, user_id=str(current_user["sub"])
        )

    return await execute_with_pipeline(
        request, "rippletrace_recent", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


# === Content ingestion ===
# Registered well above the `/{trace_id}` catch-all at the bottom of this module —
# routes are matched in declaration order, so `/sources` declared after it would be
# swallowed as a trace id.


@router.post("/ingest")
@limiter.limit("10/minute")
async def ingest_content_url(
    request: Request,
    body: IngestUrlRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Ingest a published URL. A feed becomes a subscription; a page becomes one drop point."""

    def handler(ctx):
        try:
            return content_ingest.ingest_url(
                db, url=body.url, user_id=str(current_user["sub"])
            )
        except ContentFetchError as exc:
            # A bad or non-public URL is the user's input being wrong, not a server
            # fault — surface the reason instead of a generic 500.
            raise HTTPException(
                status_code=422,
                detail={"error": "content_fetch_failed", "message": str(exc)},
            ) from exc

    result = await execute_with_pipeline(
        request, "rippletrace_ingest_url", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/detect")
@limiter.limit("5/minute")
async def detect_ripples(
    request: Request,
    limit: int = 5,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Search the web for echoes of this user's drop points that are due for a check."""

    def handler(ctx):
        try:
            return ripple_detection.detect_batch(
                db,
                user_id=str(current_user["sub"]),
                limit=max(1, min(ripple_detection.MAX_DROP_POINTS_PER_RUN, int(limit))),
            )
        except MentionSearchUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail={"error": "mention_search_unavailable", "message": str(exc)},
            ) from exc

    result = await execute_with_pipeline(
        request, "rippletrace_detect_batch", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/drop_points/{drop_point_id}/detect")
@limiter.limit("10/minute")
async def detect_ripples_for_drop_point(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        from apps.rippletrace.models import DropPointDB

        user_id = str(current_user["sub"])
        drop_point = (
            db.query(DropPointDB)
            .filter(DropPointDB.id == drop_point_id, DropPointDB.user_id == uuid_or_none(user_id))
            .first()
        )
        if drop_point is None:
            raise HTTPException(
                status_code=404,
                detail={"error": "drop_point_not_found", "message": "Drop point not found"},
            )
        try:
            return ripple_detection.detect_for_drop_point(db, drop_point, user_id=user_id)
        except MentionSearchUnavailable as exc:
            raise HTTPException(
                status_code=503,
                detail={"error": "mention_search_unavailable", "message": str(exc)},
            ) from exc

    result = await execute_with_pipeline(
        request, "rippletrace_detect_drop_point", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/drop_points/{drop_point_id}/share_drafts")
@limiter.limit("10/minute")
async def queue_share_drafts(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Ask for a piece's share drafts: an older piece, or one again. Queued, not written here: the
    `rippletrace_share_drafts` job writes them within about ten minutes (`services/share_drafts.py`).
    A copy of a cross-posted piece queues its earliest copy."""
    def handler(ctx):
        from apps.rippletrace.services.share_drafts import queue_piece

        result = queue_piece(db, str(current_user["sub"]), drop_point_id)
        if result.get("reason") == "not_found":
            raise HTTPException(
                status_code=404,
                detail={"error": "drop_point_not_found", "message": "Drop point not found"},
            )
        if result.get("reason") == "no_text":
            raise HTTPException(
                status_code=409,
                detail={"error": "no_text", "message": "This piece has no stored text to write from yet."},
            )
        return result

    return await execute_with_pipeline(
        request, "rippletrace_queue_share_drafts", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.post("/drop_points/{drop_point_id}/answers")
@limiter.limit("10/minute")
async def queue_piece_answers_route(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Ask for what a piece answers: an older piece (new ones get it automatically), or one again.
    Queued, not read here: the `rippletrace_piece_answers` job reads it within about ten minutes
    (ARTICLE_ANSWERS_SPEC B2). A copy of a cross-posted piece queues its earliest copy."""
    def handler(ctx):
        from apps.rippletrace.services.piece_answers import queue_piece_answers

        result = queue_piece_answers(db, str(current_user["sub"]), drop_point_id)
        if result.get("reason") == "not_found":
            raise HTTPException(
                status_code=404,
                detail={"error": "drop_point_not_found", "message": "Drop point not found"},
            )
        if result.get("reason") == "no_text":
            raise HTTPException(
                status_code=409,
                detail={"error": "no_text", "message": "This piece has no stored text to read yet."},
            )
        return result

    return await execute_with_pipeline(
        request, "rippletrace_queue_answers", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/drop_points/{drop_point_id}/answers")
@limiter.limit("60/minute")
async def get_piece_answers_route(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """What a piece answers, as stored (ARTICLE_ANSWERS_SPEC B2). Read from its current text when that
    reading exists; ``stale`` says it was read from older text. Only the caller's pieces."""
    def handler(ctx):
        from apps.rippletrace.services.piece_answers import get_piece_answers

        result = get_piece_answers(db, str(current_user["sub"]), drop_point_id)
        if not result.get("found"):
            raise HTTPException(
                status_code=404,
                detail={"error": "drop_point_not_found", "message": "Drop point not found"},
            )
        return result

    return await execute_with_pipeline(
        request, "rippletrace_piece_answers", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/drop_points/{drop_point_id}/links")
@limiter.limit("60/minute")
async def get_piece_links_route(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """How a piece connects to the caller's other pieces (ARTICLE_ANSWERS_SPEC §3, B3): the pieces it
    links to, the pieces linking to it, and its series neighbours with whether each pair links. Only
    the caller's pieces are read."""
    def handler(ctx):
        from apps.rippletrace.services.piece_links import piece_link_report

        result = piece_link_report(db, str(current_user["sub"]), drop_point_id)
        if not result.get("found"):
            raise HTTPException(
                status_code=404,
                detail={"error": "drop_point_not_found", "message": "Drop point not found"},
            )
        return result

    return await execute_with_pipeline(
        request, "rippletrace_piece_links", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.post("/drop_points/{drop_point_id}/citations")
@limiter.limit("10/minute")
async def record_citation(
    request: Request,
    drop_point_id: str,
    body: CitationRecord,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Record a citation the author found — RIPPLE-PINGS-NOT-ECHOES-1's replacement for the sweep.

    The page is fetched and checked with the same verifier detection used. A page that does
    not reference the drop point is refused (422) and nothing is written; one that cannot be
    read is kept `unverified` and does not score. See `services/citation_record.py`.
    """
    def handler(ctx):
        from apps.rippletrace.models import DropPointDB

        user_id = str(current_user["sub"])
        drop_point = (
            db.query(DropPointDB)
            .filter(DropPointDB.id == drop_point_id, DropPointDB.user_id == uuid_or_none(user_id))
            .first()
        )
        if drop_point is None:
            raise HTTPException(
                status_code=404,
                detail={"error": "drop_point_not_found", "message": "Drop point not found"},
            )
        try:
            return citation_record.record_citation(
                db, drop_point=drop_point, url=body.url, user_id=user_id
            )
        except citation_record.NotACitation as exc:
            raise HTTPException(
                status_code=422,
                detail={"error": "not_a_citation", "message": str(exc)},
            ) from exc
        except ValueError as exc:
            raise HTTPException(
                status_code=422,
                detail={"error": "invalid_citation", "message": str(exc)},
            ) from exc

    result = await execute_with_pipeline(
        request, "rippletrace_record_citation", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/sources")
@limiter.limit("60/minute")
async def list_content_sources(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return {"sources": content_ingest.list_sources(db, user_id=str(current_user["sub"]))}

    result = await execute_with_pipeline(
        request, "rippletrace_list_sources", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/sources/{source_id}/poll")
@limiter.limit("10/minute")
async def poll_content_source(
    request: Request,
    source_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        source = content_ingest.get_source(
            db, source_id=source_id, user_id=str(current_user["sub"])
        )
        if source is None:
            raise HTTPException(
                status_code=404,
                detail={"error": "source_not_found", "message": "Content source not found"},
            )
        outcome = content_ingest.poll_source(db, source)
        return {"source": content_ingest.source_to_dict(source), **outcome}

    result = await execute_with_pipeline(
        request, "rippletrace_poll_source", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.patch("/sources/{source_id}")
@limiter.limit("30/minute")
async def update_content_source(
    request: Request,
    source_id: str,
    body: ContentSourceUpdate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        updated = content_ingest.set_source_active(
            db,
            source_id=source_id,
            user_id=str(current_user["sub"]),
            active=body.active,
        )
        if updated is None:
            raise HTTPException(
                status_code=404,
                detail={"error": "source_not_found", "message": "Content source not found"},
            )
        return updated

    result = await execute_with_pipeline(
        request, "rippletrace_update_source", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.delete("/sources/{source_id}")
@limiter.limit("30/minute")
async def delete_content_source(
    request: Request,
    source_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        if not content_ingest.delete_source(
            db, source_id=source_id, user_id=str(current_user["sub"])
        ):
            raise HTTPException(
                status_code=404,
                detail={"error": "source_not_found", "message": "Content source not found"},
            )
        return {"deleted": True, "id": source_id}

    result = await execute_with_pipeline(
        request, "rippletrace_delete_source", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/event")
@limiter.limit("30/minute")
async def log_ripple_event(
    request: Request,
    event: RippleEvent,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        # A drop point named here must be the caller's ("bridge" is a sentinel, not a row). The
        # event lands in the caller's trace, and the trace view analyses the drop points its
        # events name, so a foreign id would have read someone else's analysis.
        dp_id = event.drop_point_id
        if dp_id and dp_id != "bridge":
            owned = (
                db.query(DropPointDB.id)
                .filter(DropPointDB.id == dp_id, DropPointDB.user_id == UUID(str(current_user["sub"])))
                .first()
            )
            if owned is None:
                raise HTTPException(
                    status_code=404,
                    detail={"error": "drop_point_not_found", "message": "Drop point not found"},
                )
        # convert direct event emission → execution_signals
        return {
            "data": {
                "status": "logged",
                "event": event.model_dump(),
            },
            "execution_signals": {
                "events": [
                    {
                        "type": "ripple_event",
                        "payload": event.model_dump(),
                    }
                ]
            },
        }

    result = await execute_with_pipeline(
        request, "rippletrace_log_event", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/causal/graph")
@limiter.limit("30/minute")
async def get_causal_graph(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return causal_engine.build_causal_graph(db, str(current_user["sub"]))

    result = await execute_with_pipeline(
        request, "rippletrace_causal_graph", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/influence/graph")
@limiter.limit("30/minute")
async def get_influence_graph(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    # Canonical, user-authable influence graph. The only prior influence_graph route lived in
    # the deprecated legacy surface router behind verify_api_key, so the user-facing GraphView
    # got 401 — and a 401 trips the client's global session-expired logout, bouncing the user
    # back to sign-in. This mirrors /causal/graph so GraphView can read it with a user token.
    from apps.rippletrace.services import influence_graph as influence_engine

    def handler(ctx):
        return influence_engine.build_influence_graph(db, str(current_user["sub"]))

    result = await execute_with_pipeline(
        request, "rippletrace_influence_graph", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/causal/chain/{drop_point_id}")
@limiter.limit("60/minute")
async def get_causal_chain_view(
    request: Request,
    drop_point_id: str,
    depth: int = 3,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        _require_own_drop_point(db, drop_point_id, current_user)
        return causal_engine.get_causal_chain(drop_point_id, db, depth=depth, user_id=str(current_user["sub"]))

    result = await execute_with_pipeline(
        request, "rippletrace_causal_chain", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/narrative/summary")
@limiter.limit("30/minute")
async def get_narrative_summary(
    request: Request,
    limit: int = 3,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return narrative_engine.narrative_summary(db, limit=limit, user_id=str(current_user["sub"]))

    result = await execute_with_pipeline(
        request, "rippletrace_narrative_summary", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/narrative/{drop_point_id}")
@limiter.limit("30/minute")
async def get_narrative(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        _require_own_drop_point(db, drop_point_id, current_user)
        return narrative_engine.generate_narrative(drop_point_id, db)

    result = await execute_with_pipeline(
        request, "rippletrace_narrative", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/predictions/summary")
@limiter.limit("30/minute")
async def get_predictions_summary(
    request: Request,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return prediction_engine.prediction_summary(db, limit=limit, user_id=str(current_user["sub"]))

    result = await execute_with_pipeline(
        request, "rippletrace_predictions_summary", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/predictions/{drop_point_id}")
@limiter.limit("30/minute")
async def get_drop_point_prediction(
    request: Request,
    drop_point_id: str,
    record_learning: bool = True,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        _require_own_drop_point(db, drop_point_id, current_user)
        return prediction_engine.predict_drop_point(
            drop_point_id, db, record_learning=record_learning
        )

    result = await execute_with_pipeline(
        request, "rippletrace_predict", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/recommendations/system")
@limiter.limit("30/minute")
async def get_system_recommendations(
    request: Request,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return recommendation_engine.system_recommendations(db, limit=limit, user_id=str(current_user["sub"]))

    result = await execute_with_pipeline(
        request, "rippletrace_recs_system", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/recommendations/summary")
@limiter.limit("30/minute")
async def get_recommendations_summary(
    request: Request,
    limit: int = 20,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        return recommendation_engine.recommendations_summary(db, limit=limit, user_id=str(current_user["sub"]))

    result = await execute_with_pipeline(
        request, "rippletrace_recs_summary", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/recommendations/{drop_point_id}")
@limiter.limit("30/minute")
async def get_drop_point_recommendation(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        _require_own_drop_point(db, drop_point_id, current_user)
        return recommendation_engine.recommend_for_drop_point(drop_point_id, db)

    result = await execute_with_pipeline(
        request, "rippletrace_recommend", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/learning/stats")
@limiter.limit("60/minute")
async def get_learning_stats(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        return learning_engine.learning_stats(db)

    result = await execute_with_pipeline(
        request, "rippletrace_learning_stats", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/learning/evaluate/{drop_point_id}")
@limiter.limit("10/minute")
async def evaluate_learning_outcome(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        _require_own_drop_point(db, drop_point_id, current_user)
        return learning_engine.evaluate_outcome(drop_point_id, db)

    result = await execute_with_pipeline(
        request, "rippletrace_learning_evaluate", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.post("/learning/adjust")
@limiter.limit("5/minute")
async def adjust_learning_thresholds(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        return learning_engine.adjust_thresholds(db)

    result = await execute_with_pipeline(
        request, "rippletrace_learning_adjust", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/playbooks")
@limiter.limit("60/minute")
async def list_playbooks_view(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        return playbook_engine.list_playbooks(db)

    result = await execute_with_pipeline(
        request, "rippletrace_playbooks_list", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/playbooks/match/{drop_point_id}")
@limiter.limit("30/minute")
async def match_playbooks_view(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        return playbook_engine.match_playbooks(drop_point_id, db)

    result = await execute_with_pipeline(
        request, "rippletrace_playbooks_match", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/playbooks/{playbook_id}")
@limiter.limit("60/minute")
async def get_playbook_view(
    request: Request,
    playbook_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        result = playbook_engine.get_playbook(playbook_id, db)
        if result is None:
            raise HTTPException(status_code=404, detail=f"Playbook {playbook_id} not found")
        return result

    result = await execute_with_pipeline(
        request, "rippletrace_playbook_get", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/strategies")
@limiter.limit("60/minute")
async def list_strategies_view(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        return strategy_engine.list_strategies(db)

    result = await execute_with_pipeline(
        request, "rippletrace_strategies_list", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/strategies/build")
@limiter.limit("10/minute")
async def build_strategies_view(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        return strategy_engine.build_strategies(db)

    result = await execute_with_pipeline(
        request, "rippletrace_strategies_build", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/strategies/match/{drop_point_id}")
@limiter.limit("30/minute")
async def match_strategies_view(
    request: Request,
    drop_point_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        return strategy_engine.match_strategies(drop_point_id, db)

    result = await execute_with_pipeline(
        request, "rippletrace_strategies_match", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/strategies/{strategy_id}")
@limiter.limit("60/minute")
async def get_strategy_view(
    request: Request,
    strategy_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_admin_principal),
):
    def handler(ctx):
        result = strategy_engine.get_strategy(strategy_id, db)
        if result is None:
            raise HTTPException(status_code=404, detail=f"Strategy {strategy_id} not found")
        return result

    result = await execute_with_pipeline(
        request, "rippletrace_strategy_get", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/event/{event_id}/downstream")
@limiter.limit("60/minute")
async def get_event_downstream(
    request: Request,
    # `UUID`, not `str`: the runtime's `get_downstream_relationships` does
    # `uuid.UUID(str(event_id))`, so a malformed id raised ValueError from inside the
    # handler and surfaced as a 500 with the raw parser message ("badly formed
    # hexadecimal UUID string"). Declaring the type moves that to FastAPI, which answers
    # 422 — and the OpenAPI schema stops advertising this as a free-form string. The
    # runtime signature is `str | uuid.UUID`, so passing the parsed object is supported.
    # Walk-log item 3.
    event_id: UUID,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        _require_own_event(db, event_id, current_user)
        return rippletrace_service.get_downstream_effects(db, event_id)

    result = await execute_with_pipeline(
        request, "rippletrace_event_downstream", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


@router.get("/event/{event_id}/upstream")
@limiter.limit("60/minute")
async def get_event_upstream(
    request: Request,
    event_id: UUID,  # see the note on the downstream route above
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        _require_own_event(db, event_id, current_user)
        return rippletrace_service.get_upstream_causes(db, event_id)

    result = await execute_with_pipeline(
        request, "rippletrace_event_upstream", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )
    return result


# ── Containers ───────────────────────────────────────────────────────────────────
#
# A container is the project or series a piece belongs to — "2025 ChatGPT Case Study Series"
# (TITLE_AS_CONTAINER_SPEC §4). ★ Confirmed, never inferred: the corpus can measure which
# words recur, but three engines treat `tagged_entities` as a fact about the author's body of
# work, and an inferred identity that is wrong is worse than none.


class ContainerDecision(BaseModel):
    name: str
    note: Optional[str] = None


@router.get("/containers/candidates")
@limiter.limit("30/minute")
async def list_container_candidates(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Phrases recurring across enough of this author's titles to be worth asking about.

    Derived on demand rather than stored: a stored candidate list drifts out of step with the
    drops it was derived from, and there is nothing to remember — an unanswered question is
    just a measurement of the current corpus.
    """
    user_id = str(current_user["sub"])

    def handler(_ctx):
        return {"candidates": container_service.detect_candidates(db, user_id)}

    return await execute_with_pipeline(
        request, "rippletrace_container_candidates", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/containers")
@limiter.limit("60/minute")
async def list_containers(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(_ctx):
        return {"containers": container_service.list_containers(db, user_id)}

    return await execute_with_pipeline(
        request, "rippletrace_containers_list", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/containers/performance")
@limiter.limit("60/minute")
async def container_performance(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """What each confirmed container has actually done.

    ★ Computed, never stored. Owner's call 2026-09-07 — aggregate over the tag rather than
    build a second record, because every performance question about a series is already
    answerable from the drops that carry it. A stored summary would be a copy of numbers that
    move whenever a ping lands.
    """
    user_id = str(current_user["sub"])

    def handler(_ctx):
        return {"containers": container_service.list_container_performance(db, user_id)}

    return await execute_with_pipeline(
        request, "rippletrace_containers_perf", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/containers/{container_id}")
@limiter.limit("60/minute")
async def container_detail(
    request: Request,
    container_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """One container, with its pieces best-travelled first.

    Date order buries the answer to the question a writer actually has about a series — which
    pieces worked.
    """
    user_id = str(current_user["sub"])

    def handler(_ctx):
        detail = container_service.get_container_detail(db, user_id, container_id)
        if detail is None:
            raise ValueError("HTTP_404:container not found")
        return detail

    return await execute_with_pipeline(
        request, "rippletrace_containers_detail", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.post("/containers/confirm")
@limiter.limit("30/minute")
async def confirm_container(
    request: Request,
    data: ContainerDecision,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Record that this IS a work of yours, and tag every drop whose title carries it.

    Tagging happens here rather than at read time so the three engines that read
    `tagged_entities` see it without knowing this feature exists.
    """
    user_id = str(current_user["sub"])

    def handler(_ctx):
        result = container_service.confirm_container(db, user_id, name=data.name, note=data.note)
        if result is None:
            raise ValueError("HTTP_422:a container needs a name")
        return result

    return await execute_with_pipeline(
        request, "rippletrace_containers_confirm", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.post("/containers/dismiss")
@limiter.limit("30/minute")
async def dismiss_container(
    request: Request,
    data: ContainerDecision,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Record that this is NOT a container, so it stops being proposed.

    Drops already tagged keep the entity: a dismissal says "stop asking", not "pretend it was
    never true", and silently rewriting history the engines have reasoned over is the thing
    this whole feature exists to avoid.
    """
    user_id = str(current_user["sub"])

    def handler(_ctx):
        result = container_service.dismiss_container(db, user_id, name=data.name)
        if result is None:
            raise ValueError("HTTP_422:a container needs a name")
        return result

    return await execute_with_pipeline(
        request, "rippletrace_containers_dismiss", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


# ── Published writing (WORK_MODEL_SPEC §5, phase B) ───────────────────────────────────────


@router.get("/content/archive")
@limiter.limit("60/minute")
async def content_archive_status(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """How much of your published writing is stored and recallable, per platform."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.rippletrace.services.content_archive import archive_status
        return archive_status(db, user_id=user_id)

    return await execute_with_pipeline(
        request, "rippletrace.content.status", materialized(handler), user_id=user_id, metadata={"db": db}
    )


@router.post("/content/archive")
@limiter.limit("6/minute")
async def content_archive_step(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Store and remember a batch now, rather than waiting for the scheduled run. One platform
    request per piece fetched, with a short pause between them."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.rippletrace.services.content_archive import archive_step
        return archive_step(db, user_id=user_id)

    return await execute_with_pipeline(
        request, "rippletrace.content.archive", materialized(handler), user_id=user_id, metadata={"db": db}
    )


# The catch-all comes last. Declared above the containers routes until 2026-11-02, it answered
# `GET /containers` with an empty trace graph; FastAPI matches routes in declaration order.
# ── The agent's proposals (AGENT_DOMAIN_ACCESS_SPEC §11.2) ──────────────────────────────────────────────────────────
# A link to add, share drafts for an older piece, a citation to check: each answered beside its piece.


class RippleProposalDismissInput(BaseModel):
    note: Optional[str] = Field(None, max_length=600)


def _ripple_proposal_refused(exc) -> HTTPException:
    return HTTPException(status_code=409, detail={"error": "proposal_refused", "message": str(exc)})


@router.get("/proposals/waiting")
@limiter.limit("60/minute")
async def waiting_ripple_proposals(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """How many of the agent's RippleTrace proposals wait: the Collaborator's count. Reads only."""
    def handler(ctx):
        from apps.rippletrace.services.ripple_proposals import waiting

        return waiting(db, str(current_user["sub"]))

    return await execute_with_pipeline(
        request, "rippletrace.proposals.waiting", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/proposals")
@limiter.limit("60/minute")
async def list_ripple_proposals(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The agent's open proposals about the caller's pieces. One that no longer applies is closed as stale on read."""
    def handler(ctx):
        from apps.rippletrace.services.ripple_proposals import for_user

        return for_user(db, str(current_user["sub"]))

    return await execute_with_pipeline(
        request, "rippletrace.proposals.list", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.post("/proposals/{proposal_id}/accept")
@limiter.limit("30/minute")
async def accept_ripple_proposal(
    request: Request,
    proposal_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Accept: a link becomes a task, share drafts are queued, a citation is checked by the verifier."""
    def handler(ctx):
        from apps.rippletrace.services.ripple_proposals import RippleProposalRefused, accept

        try:
            return accept(db, str(current_user["sub"]), proposal_id)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail="proposal not found") from exc
        except RippleProposalRefused as exc:
            raise _ripple_proposal_refused(exc) from exc

    return await execute_with_pipeline(
        request, "rippletrace.proposals.accept", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.post("/proposals/{proposal_id}/dismiss")
@limiter.limit("30/minute")
async def dismiss_ripple_proposal(
    request: Request,
    proposal_id: str,
    data: RippleProposalDismissInput,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Dismiss, with an optional note the agent is shown. Nothing about the piece changes."""
    def handler(ctx):
        from apps.rippletrace.services.ripple_proposals import RippleProposalRefused, dismiss

        try:
            return dismiss(db, str(current_user["sub"]), proposal_id, data.note)
        except LookupError as exc:
            raise HTTPException(status_code=404, detail="proposal not found") from exc
        except RippleProposalRefused as exc:
            raise _ripple_proposal_refused(exc) from exc

    return await execute_with_pipeline(
        request, "rippletrace.proposals.dismiss", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )


@router.get("/{trace_id}")
@limiter.limit("60/minute")
async def get_trace_graph(
    request: Request,
    trace_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    def handler(ctx):
        from apps.rippletrace.services.rippletrace_service import count_trace_events

        user_id = str(current_user["sub"])
        events = count_trace_events(db, trace_id, user_id)

        if events == 0:
            return {
                "trace_id": trace_id,
                "nodes": [],
                "edges": [],
                "root_event": None,
                "terminal_events": [],
                "ripple_span": {
                    "node_count": 0,
                    "edge_count": 0,
                    "depth": 0,
                    "terminal_count": 0,
                },
                "insights": {
                    "root_cause": None,
                    "dominant_path": [],
                    "failure_clusters": [],
                    "summary": "No causal insight available for this trace.",
                    "recommendations": [],
                },
            }

        # Scoped to the caller (FR-60): a trace that touches another user's events shows only yours.
        graph = build_trace_graph(db, trace_id, user_id=user_id)

        return {
            "trace_id": trace_id,
            "nodes": graph["nodes"],
            "edges": graph["edges"],
            "root_event": detect_root_event(db, trace_id, user_id=user_id),
            "terminal_events": detect_terminal_events(db, trace_id, user_id=user_id),
            "ripple_span": calculate_ripple_span(db, trace_id, user_id=user_id),
            "insights": generate_trace_insights(db, trace_id, user_id),
        }

    return await execute_with_pipeline(
        request, "rippletrace_trace_graph", materialized(handler), user_id=str(current_user["sub"]), metadata={"db": db}
    )

