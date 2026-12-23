"""Capacity and runway (CAPACITY_AND_RUNWAY_SPEC phase 1): the person's dated readings of what they can spend and
what goes out each month, and the runway derived from them. Feasibility, never a score (§5.5)."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from AINDY.core.execution_helper import execute_with_pipeline_sync
from AINDY.db.database import get_db
from AINDY.platform_layer.rate_limiter import limiter
from AINDY.services.auth_service import get_current_user

router = APIRouter(prefix="/capacity", tags=["Capacity"])


def _execute(request: Request, route_name: str, handler, *, db: Session, user_id: str, input_payload=None):
    result = execute_with_pipeline_sync(
        request=request,
        route_name=route_name,
        handler=handler,
        user_id=user_id,
        input_payload=input_payload or {},
        metadata={"db": db, "source": "capacity_router"},
        return_result=True,
    )
    if not result.success:
        raise HTTPException(
            status_code=int(result.metadata.get("status_code", 500)),
            detail=result.metadata.get("detail") or result.error or "Execution failed",
        )
    return result.data


def _call(fn):
    """A refusal is a 422, someone else's or a missing reading a 404."""
    try:
        return fn()
    except LookupError:
        raise HTTPException(status_code=404, detail="Reading not found")
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))


class CapacityReading(BaseModel):
    liquid_balance: float  # available to spend, not net worth
    monthly_burn: float    # outgoings per month, never net of income
    currency: str | None = Field(default=None, max_length=3)
    scope: str | None = None  # combined | personal | business
    as_of: date | None = None
    note: str | None = Field(default=None, max_length=500)


@router.get("")
@limiter.limit("60/minute")
def capacity_overview_route(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The latest reading per scope with its runway in months, its age and its trend, and the recent readings."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.capacity import overview

        return overview(db, user_id)

    return _execute(request, "capacity.overview", handler, db=db, user_id=user_id)


@router.post("")
@limiter.limit("30/minute")
def capacity_record_route(
    request: Request,
    body: CapacityReading,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Record a reading. Append-only: an earlier reading is never edited (CAPACITY_AND_RUNWAY_SPEC §5.3)."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.capacity import record

        return _call(lambda: record(db, user_id, **body.model_dump()))

    return _execute(request, "capacity.record", handler, db=db, user_id=user_id)


@router.delete("/{reading_id}")
@limiter.limit("30/minute")
def capacity_delete_route(
    request: Request,
    reading_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Delete one of your readings (a mistake)."""
    user_id = str(current_user["sub"])

    def handler(_ctx):
        from apps.masterplan.services.capacity import delete

        return _call(lambda: delete(db, user_id, reading_id))

    return _execute(request, "capacity.delete", handler, db=db, user_id=user_id)
