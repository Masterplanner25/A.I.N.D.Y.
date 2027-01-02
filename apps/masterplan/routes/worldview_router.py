"""Worldview (WORLDVIEW_AND_KNOWLEDGE_SPEC phase A): the positions the person holds, proposed or stated, and decided
only by the person. Feeds the loop, never the score."""
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from AINDY.core.execution_helper import execute_with_pipeline_sync
from AINDY.db.database import get_db
from AINDY.platform_layer.rate_limiter import limiter
from AINDY.services.auth_service import get_current_user

router = APIRouter(prefix="/positions", tags=["Worldview"])


def _execute(request: Request, route_name: str, handler, *, db: Session, user_id: str, input_payload=None):
    result = execute_with_pipeline_sync(
        request=request,
        route_name=route_name,
        handler=handler,
        user_id=user_id,
        input_payload=input_payload or {},
        metadata={"db": db, "source": "worldview_router"},
        return_result=True,
    )
    if not result.success:
        raise HTTPException(
            status_code=int(result.metadata.get("status_code", 500)),
            detail=result.metadata.get("detail") or result.error or "Execution failed",
        )
    return result.data


def _call(fn):
    """A refusal is a 422, someone else's or a missing position a 404."""
    try:
        return fn()
    except LookupError:
        raise HTTPException(status_code=404, detail="Position not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


class StatedPosition(BaseModel):
    statement: str = Field(max_length=300)


class PositionDecision(BaseModel):
    decision: str  # held | denied | skipped


class ChallengeDecision(BaseModel):
    decision: str  # changed | both | earlier
    statement: str | None = Field(default=None, max_length=300)  # the later position, in the person's own words


@router.get("")
@limiter.limit("60/minute")
def positions_overview_route(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Questions where later writing pushes against a held position, proposals waiting for a decision, held positions with their evidence, abandoned ones, and the counts of denied
    and skipped proposals."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.worldview import overview

        return overview(db, user_id)

    return _execute(request, "positions.overview", handler, db=db, user_id=user_id)


@router.post("")
@limiter.limit("30/minute")
def positions_state_route(
    request: Request,
    body: StatedPosition,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """State a position: held at once. The person's word outranks an earlier denial of the same position."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.worldview import state

        return _call(lambda: state(db, user_id, body.statement))

    return _execute(request, "positions.state", handler, db=db, user_id=user_id)


@router.post("/challenges/{challenge_id}/decide")
@limiter.limit("60/minute")
def positions_challenge_route(
    request: Request,
    challenge_id: str,
    body: ChallengeDecision,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Answer a question: changed (the earlier is abandoned, the later held), both, or earlier (still held)."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.worldview import decide_challenge

        return _call(lambda: decide_challenge(db, user_id, challenge_id, body.decision, body.statement))

    return _execute(request, "positions.challenge", handler, db=db, user_id=user_id)


@router.post("/{position_id}/decide")
@limiter.limit("60/minute")
def positions_decide_route(
    request: Request,
    position_id: str,
    body: PositionDecision,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Decide a proposal: held, denied (never proposed or used again) or skipped."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.worldview import decide

        return _call(lambda: decide(db, user_id, position_id, body.decision))

    return _execute(request, "positions.decide", handler, db=db, user_id=user_id)


@router.post("/{position_id}/reword")
@limiter.limit("30/minute")
def positions_reword_route(
    request: Request,
    position_id: str,
    body: StatedPosition,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Put a proposed or held position in the person's own words, and hold it. Its evidence and dates stay."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.worldview import reword

        return _call(lambda: reword(db, user_id, position_id, body.statement))

    return _execute(request, "positions.reword", handler, db=db, user_id=user_id)


@router.post("/{position_id}/abandon")
@limiter.limit("30/minute")
def positions_abandon_route(
    request: Request,
    position_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """No longer held. Kept, never deleted."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.worldview import abandon

        return _call(lambda: abandon(db, user_id, position_id))

    return _execute(request, "positions.abandon", handler, db=db, user_id=user_id)


@router.post("/{position_id}/hold")
@limiter.limit("30/minute")
def positions_hold_route(
    request: Request,
    position_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Hold an abandoned position again."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.worldview import hold_again

        return _call(lambda: hold_again(db, user_id, position_id))

    return _execute(request, "positions.hold", handler, db=db, user_id=user_id)
