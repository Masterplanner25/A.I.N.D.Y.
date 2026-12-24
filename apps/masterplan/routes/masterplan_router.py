from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from AINDY.core.execution_gate import to_envelope
from AINDY.core.execution_helper import execute_with_pipeline
from AINDY.db.database import get_db
from AINDY.platform_layer.rate_limiter import limiter
from AINDY.services.auth_service import get_current_user

from apps.masterplan.services.plan_refinements import change

router = APIRouter(prefix="/masterplans", tags=["MasterPlans"])


def _with_execution_envelope(payload):
    envelope = to_envelope(
        eu_id=None,
        trace_id=None,
        status="SUCCESS",
        output=None,
        error=None,
        duration_ms=None,
        attempt_count=1,
    )
    if hasattr(payload, "status_code") and hasattr(payload, "body"):
        return payload
    if isinstance(payload, dict):
        data = payload.get("data")
        result = dict(data) if isinstance(data, dict) else dict(payload)
        result.setdefault("execution_envelope", envelope)
        return result
    return {"data": payload, "execution_envelope": envelope}


def _flow_failure(result: dict) -> str:
    direct_error = result.get("error")
    if isinstance(direct_error, str) and direct_error:
        return direct_error
    for key in ("data", "result"):
        payload = result.get(key)
        if isinstance(payload, dict):
            nested_error = payload.get("error") or payload.get("message")
            if isinstance(nested_error, str) and nested_error:
                return nested_error
    return ""


def _masterplan_http_detail(code: int, message: str):
    normalized = str(message or "").strip()
    lowered = normalized.lower()
    if code == 404 and "plan not found" in lowered:
        return {"error": "masterplan_not_found", "message": "Masterplan not found"}
    if code == 422 and "anchor_date must be iso format" in lowered:
        return {"error": "invalid_anchor_date", "message": "anchor_date must be ISO format"}
    return normalized or f"HTTP_{code}"


def _run_flow_masterplan(flow_name: str, payload: dict, db: Session, user_id: str):
    from AINDY.runtime.flow_engine import run_flow
    result = run_flow(flow_name, payload, db=db, user_id=user_id)
    if result.get("status") == "FAILED":
        error = _flow_failure(result)
        if error.startswith("HTTP_"):
            parts = error.split(":", 1)
            code = int(parts[0].replace("HTTP_", ""))
            msg = parts[1] if len(parts) > 1 else error
            raise HTTPException(status_code=code, detail=_masterplan_http_detail(code, msg))
        raise HTTPException(status_code=500, detail=error or f"{flow_name} failed")
    return result.get("data")


# ------------------------------
# LOCK FROM GENESIS
# ------------------------------
@router.post("/lock")
@limiter.limit("30/minute")
async def lock_from_genesis(
    request: Request,
    payload: dict,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import lock_from_genesis as svc_lock
        return svc_lock(
            db,
            user_id=user_id,
            session_id=payload.get("session_id"),
            draft=payload.get("draft", {}),
        )

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.lock_from_genesis",
        handler=handler,
        user_id=user_id,
        input_payload=payload,
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


# ------------------------------
# LOCK PLAN
# ------------------------------
@router.post("/{plan_id}/lock")
@limiter.limit("30/minute")
async def lock_plan(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    # Through the pipeline for the same reason as masterplan.get: called directly, the
    # flow's HTTP_404 for a missing plan is raised pre-pipeline and the guard turns it
    # into an opaque 500.
    def handler(ctx):
        return _with_execution_envelope(
            _run_flow_masterplan("masterplan_lock", {"plan_id": plan_id}, db, user_id)
        )

    return await execute_with_pipeline(
        request=request,
        route_name="masterplan.lock_plan",
        handler=handler,
        user_id=user_id,
        metadata={"db": db},
    )


# ------------------------------
# LIST
# ------------------------------
@router.get("/")
@limiter.limit("60/minute")
async def list_masterplans(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import list_masterplans as svc_list
        return svc_list(db, user_id=user_id)

    return await execute_with_pipeline(
        request=request,
        route_name="masterplan.list",
        handler=handler,
        user_id=user_id,
        metadata={"db": db},
    )


# ------------------------------
# THE AGENT'S PROPOSALS (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.11)
# ------------------------------
@router.get("/proposals/waiting")
@limiter.limit("60/minute")
async def get_waiting_plan_proposals(
    request: Request,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """How many of the agent's proposals wait on the active plan: the Collaborator's count. Reads only."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.plan_proposals import waiting

        return waiting(db, user_id)

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.proposals.waiting",
        handler=handler,
        user_id=user_id,
        input_payload={},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


@router.get("/{plan_id}/proposals")
@limiter.limit("60/minute")
async def get_plan_proposals(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The agent's open proposals for this plan. Accepting one is the review with it staged (`POST /refine` with
    `proposal_ids`); a proposal changes nothing on its own."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.plan_proposals import for_plan

        plan = assert_masterplan_owned(db, plan_id, user_id)
        return for_plan(db, plan)

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.proposals",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


class ProposalDismissRequest(BaseModel):
    note: Optional[str] = Field(None, max_length=600)


@router.post("/{plan_id}/proposals/{proposal_id}/dismiss")
@limiter.limit("30/minute")
async def dismiss_plan_proposal_route(
    request: Request,
    plan_id: int,
    proposal_id: str,
    body: ProposalDismissRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Dismiss one of the agent's proposals, with an optional note the agent is shown. The plan does not change."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.plan_proposals import ProposalRefused, dismiss

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            return dismiss(db, plan, proposal_id, body.note)
        except ProposalRefused as exc:
            raise HTTPException(
                status_code=409, detail={"error": "proposal_refused", "message": str(exc)}
            ) from exc

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.proposals.dismiss",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id, "proposal_id": proposal_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


# ------------------------------
# GET SINGLE
# ------------------------------
@router.get("/{plan_id}")
@limiter.limit("60/minute")
async def get_masterplan(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    # Runs through the pipeline like every other managed route. Called directly, the
    # flow's HTTPException was raised before pipeline entry, so the route guard rewrote
    # it as RouteExecutionViolation and the caller got an opaque 500 — which is why the
    # underlying JSON-serialization failure went undiagnosed. A 404 for a missing plan
    # was equally invisible.
    def handler(ctx):
        return _run_flow_masterplan("masterplan_get", {"plan_id": plan_id}, db, user_id)

    return await execute_with_pipeline(
        request=request,
        route_name="masterplan.get",
        handler=handler,
        user_id=user_id,
        metadata={"db": db},
    )


# ------------------------------
# ANCHOR
# ------------------------------
class AnchorRequest(BaseModel):
    anchor_date: Optional[str] = None
    goal_value: Optional[float] = None
    goal_unit: Optional[str] = None
    goal_description: Optional[str] = None


@router.put("/{plan_id}/anchor")
@limiter.limit("30/minute")
async def set_masterplan_anchor(
    request: Request,
    plan_id: int,
    body: AnchorRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import set_masterplan_anchor as svc_anchor
        return svc_anchor(
            db,
            user_id=user_id,
            plan_id=plan_id,
            anchor_date=body.anchor_date,
            goal_value=body.goal_value,
            goal_unit=body.goal_unit,
            goal_description=body.goal_description,
        )

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.set_anchor",
        handler=handler,
        user_id=user_id,
        input_payload=body.model_dump(),
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


# ------------------------------
# PROJECTION
# ------------------------------
@router.get("/{plan_id}/projection")
@limiter.limit("60/minute")
async def get_masterplan_projection(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import get_masterplan_projection as svc_projection
        return svc_projection(db, user_id=user_id, plan_id=plan_id)

    return await execute_with_pipeline(
        request=request,
        route_name="masterplan.projection",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )


# ------------------------------
# ACTIVATE
# ------------------------------
@router.post("/{plan_id}/activate")
@limiter.limit("30/minute")
async def activate_masterplan(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(ctx):
        return _with_execution_envelope(
            _run_flow_masterplan("masterplan_activate", {"plan_id": plan_id}, db, user_id)
        )

    return await execute_with_pipeline(
        request=request,
        route_name="masterplan.activate",
        handler=handler,
        user_id=user_id,
        metadata={"db": db},
    )


@router.post("/{plan_id}/activate-cascade")
@limiter.limit("30/minute")
async def activate_masterplan_cascade(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(ctx):
        import uuid
        from AINDY.kernel.syscall_dispatcher import SyscallContext, get_dispatcher

        syscall_ctx = SyscallContext(
            execution_unit_id=str(uuid.uuid4()),
            user_id=user_id,
            capabilities=["masterplan.cascade_activate"],
            trace_id="",
            metadata={"_db": db},
        )
        result = get_dispatcher().dispatch(
            "sys.v1.masterplan.cascade_activate",
            {"masterplan_id": str(plan_id), "user_id": user_id},
            syscall_ctx,
        )
        if result["status"] != "success":
            raise HTTPException(status_code=500, detail=result.get("error") or "cascade activation failed")
        data = result.get("data") or {}
        return {
            "activated": data.get("activated_task_ids", []),
            "count": int(data.get("count") or 0),
            "masterplan_id": str(plan_id),
        }

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.activate_cascade",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


# ------------------------------
# STRATEGY LAYER — read, propose, confirm
# ------------------------------
# STRATEGY_LAYER_SPEC §8 step 3b. The layer was real data nobody could see; these are the
# first routes that read it. Phase advance is a PROPOSAL the human confirms (§6 Q8), which is
# why it is two routes and not a status field on the plan.


# MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2: every move that changes the plan in place records a refinement, with the
# person's reason when they give one (optional on a single move, decision 3).
_REASON = Field(None, max_length=1000)


class RefinementReasonRequest(BaseModel):
    reason: Optional[str] = _REASON


class PhaseAdvanceConfirmRequest(BaseModel):
    phase_id: str
    reason: Optional[str] = _REASON


class PaceConfirmRequest(BaseModel):
    decision: str  # "retarget" — the only confirmable decision today (services/pace.py)
    reason: Optional[str] = _REASON


def _refined(db, plan_id, user_id, changes, *, reason=None, trigger="owner", evidence=None) -> None:
    """Record a refinement after a move succeeded. Never raises: the move has already been made."""
    from apps.masterplan.services.plan_refinements import record

    record(
        db, masterplan_id=plan_id, user_id=user_id, changes=changes,
        trigger=trigger, reason=reason, evidence=evidence,
    )


def _named(db, model_name: str, row_id):
    """{"id", "name"} for an objective or phase, so a refinement reads without joins."""
    if not row_id:
        return None
    from apps.masterplan import strategy_layer

    model = getattr(strategy_layer, model_name)
    row = db.query(model).filter(model.id == str(row_id)).first()
    return {"id": str(row_id), "name": row.name if row is not None else None}


@router.get("/{plan_id}/strategy-layer")
@limiter.limit("60/minute")
async def get_strategy_layer(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services import strategy_layer_service as layer
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.phase_advance import (
            objective_rollup,
            phase_task_counts,
            strategy_task_counts,
        )

        plan = assert_masterplan_owned(db, plan_id, user_id)
        return {
            "masterplan_id": plan.id,
            "phase": plan.phase,
            "objectives": layer.list_objectives(db, masterplan_id=plan.id),
            "phases": layer.list_phases(db, masterplan_id=plan.id),
            "task_counts": phase_task_counts(db, masterplan_id=plan.id, user_id=user_id),
            "strategy_task_counts": strategy_task_counts(
                db, masterplan_id=plan.id, user_id=user_id
            ),
            "objective_rollup": objective_rollup(db, masterplan_id=plan.id, user_id=user_id),
            "strategies": layer.list_strategies(db, masterplan_id=plan.id),
            "unhoused_emergent": layer.unhoused_emergent_strategies(db, masterplan_id=plan.id),
        }

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.strategy_layer",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


def _iso_day(value):
    from datetime import date as _date

    if not value:
        return None
    try:
        return _date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _with_runway_for_phase(db, user_id, result):
    """CAPACITY_AND_RUNWAY_SPEC §4: the phase the proposal would open, against the person's runway. Evidence only."""
    if not isinstance(result, dict) or result.get("phase") is None:
        return result
    from datetime import datetime as _dt, timedelta as _td, timezone as _tz

    from apps.masterplan.services.capacity import DAYS_PER_MONTH, for_proposal

    nxt = result.get("next_phase") or {}
    months = nxt.get("duration_months") if result.get("proposed") else None
    if months:
        until = _dt.now(_tz.utc).date() + _td(days=round(months * DAYS_PER_MONTH))
    else:
        until = _iso_day((result.get("evidence") or {}).get("window_end"))
        months = None
    result["runway"] = for_proposal(db, user_id, until=until, needs_months=months)
    return result


def _with_runway_for_pace(db, user_id, result):
    """CAPACITY_AND_RUNWAY_SPEC §4: the date a retarget would commit to, against the person's runway. Evidence only:
    a retarget past it is named, never refused."""
    if not isinstance(result, dict) or "evidence" not in result:
        return result
    from apps.masterplan.services.capacity import for_proposal

    ev = result.get("evidence") or {}
    until = _iso_day(ev.get("projected_completion_date")) or _iso_day(ev.get("target_date"))
    result["runway"] = for_proposal(db, user_id, until=until)
    return result


@router.get("/{plan_id}/phase-advance")
@limiter.limit("60/minute")
async def get_phase_advance_proposal(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """What the system proposes about the plan's current phase. Reads only."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.phase_advance import propose_phase_advance

        plan = assert_masterplan_owned(db, plan_id, user_id)
        result = propose_phase_advance(db, masterplan_id=plan.id, user_id=user_id)
        return _with_runway_for_phase(db, user_id, result)

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.phase_advance.propose",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


@router.post("/{plan_id}/phase-advance/confirm")
@limiter.limit("30/minute")
async def confirm_phase_advance_route(
    request: Request,
    plan_id: int,
    body: PhaseAdvanceConfirmRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The human's half: close the proposed phase, open the next, get the review back."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.phase_advance import confirm_phase_advance

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            result = confirm_phase_advance(
                db, masterplan_id=plan.id, phase_id=body.phase_id, user_id=user_id
            )
        except ValueError as exc:
            raise _refused(exc) from exc
        completed = (result or {}).get("completed") or {}
        activated = (result or {}).get("activated") or {}
        changes = [change("phase_closed", completed.get("id") or body.phase_id, completed.get("name"),
                          "active", "completed")]
        if activated.get("id"):
            changes.append(change("phase_opened", activated["id"], activated.get("name"), "pending", "active"))
        _refined(db, plan.id, user_id, changes, reason=body.reason, trigger="phase_advance",
                 evidence=(result or {}).get("review"))
        return result

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.phase_advance.confirm",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id, "phase_id": body.phase_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


def _refused(exc: ValueError) -> HTTPException:
    # Not the current phase, nothing to decline, nothing to reopen. The state is what it was;
    # the caller asked for something the plan cannot do right now.
    return HTTPException(
        status_code=409, detail={"error": "phase_advance_refused", "message": str(exc)}
    )


@router.post("/{plan_id}/phase-advance/dismiss")
@limiter.limit("30/minute")
async def dismiss_phase_advance_route(
    request: Request,
    plan_id: int,
    body: PhaseAdvanceConfirmRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The human's other half: "not done". The proposal returns when the phase's work changes."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.phase_advance import dismiss_phase_advance

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            return dismiss_phase_advance(
                db, masterplan_id=plan.id, phase_id=body.phase_id, user_id=user_id
            )
        except ValueError as exc:
            raise _refused(exc) from exc

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.phase_advance.dismiss",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id, "phase_id": body.phase_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


# ── PACE — posture × ETA drift, as a proposal ─────────────────────────────────────────────────
#
# BUILD_PLAN "Risk posture & ETA drift → actuation". The daily ETA job measures drift; the plan's
# posture sets how much of it is tolerable; past that the system proposes and the human confirms
# (retarget, a refine) or dismisses. See services/pace.py.


@router.get("/{plan_id}/pace")
@limiter.limit("60/minute")
async def get_pace_proposal(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """What the system proposes about the plan's pace. Reads only."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.pace import propose_pace_review

        plan = assert_masterplan_owned(db, plan_id, user_id)
        result = propose_pace_review(db, masterplan_id=plan.id, user_id=user_id)
        return _with_runway_for_pace(db, user_id, result)

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.pace.propose",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


@router.post("/{plan_id}/pace/confirm")
@limiter.limit("30/minute")
async def confirm_pace_route(
    request: Request,
    plan_id: int,
    body: PaceConfirmRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The human's half: `retarget` moves the target date to the projected completion."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.pace import confirm_pace_review

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            result = confirm_pace_review(db, masterplan_id=plan.id, user_id=user_id, decision=body.decision)
        except ValueError as exc:
            raise _pace_refused(exc) from exc
        result = result or {}
        _refined(
            db, plan.id, user_id,
            [change("target_date_moved", plan.id, "target date",
                    result.get("target_date_from"), result.get("target_date_to"))],
            reason=body.reason, trigger="pace", evidence={"decision": body.decision},
        )
        return result

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.pace.confirm",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id, "decision": body.decision},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


@router.post("/{plan_id}/pace/dismiss")
@limiter.limit("30/minute")
async def dismiss_pace_route(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The human's other half: "noted". The proposal returns when drift moves past the tolerance again."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.pace import dismiss_pace_review

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            return dismiss_pace_review(db, masterplan_id=plan.id, user_id=user_id)
        except ValueError as exc:
            raise _pace_refused(exc) from exc

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.pace.dismiss",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


def _pace_refused(exc: ValueError) -> HTTPException:
    return HTTPException(status_code=409, detail={"error": "pace_refused", "message": str(exc)})


# STRATEGY_LAYER_SPEC §8 step 3b(v). A strategy whose every attached task is complete is
# proposed for a verdict; the human concludes it through the existing verdict routes
# (`/strategies/{id}/conclude`, `/abandon`) or declines. See services/strategy_conclude.py —
# the third instance of the proposal shape, after phase advance and pace.


def _conclusion_refused(exc: ValueError) -> HTTPException:
    return HTTPException(
        status_code=409, detail={"error": "conclusion_refused", "message": str(exc)}
    )


@router.get("/{plan_id}/strategy-conclusions")
@limiter.limit("60/minute")
async def get_strategy_conclusion_proposals(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Which active strategies have finished their work and are asking for a verdict. Reads only."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.strategy_conclude import propose_strategy_conclusions

        from apps.masterplan.services.plan_proposals import agent_concludes

        plan = assert_masterplan_owned(db, plan_id, user_id)
        result = propose_strategy_conclusions(db, masterplan_id=plan.id, user_id=user_id)
        # MASTERPLAN_REFINE_VS_REVISE_SPEC §7.11 decision 5: the agent's conclude on the same strategy shares this card.
        agent = agent_concludes(db, plan)
        for entry in result.get("proposed") or []:
            entry["agent"] = agent.get(str(entry["strategy"]["id"]))
        return result

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.conclusion.propose",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


@router.post("/{plan_id}/strategies/{strategy_id}/conclusion/dismiss")
@limiter.limit("30/minute")
async def dismiss_strategy_conclusion_route(
    request: Request,
    plan_id: int,
    strategy_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The human's other half: "not done". Returns when the strategy's attached tasks change."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.strategy_conclude import dismiss_strategy_conclusion

        from apps.masterplan.services.plan_proposals import dismiss_with_rule

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            result = dismiss_strategy_conclusion(
                db, masterplan_id=plan.id, strategy_id=strategy_id, user_id=user_id
            )
        except ValueError as exc:
            raise _conclusion_refused(exc) from exc
        dismiss_with_rule(db, plan, strategy_id)
        return result

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.conclusion.dismiss",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id, "strategy_id": strategy_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


@router.post("/{plan_id}/phases/{phase_id}/reopen")
@limiter.limit("30/minute")
async def reopen_phase_route(
    request: Request,
    plan_id: int,
    phase_id: str,
    body: Optional[RefinementReasonRequest] = None,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Reverse a confirmation. Only the most recently closed phase can reopen."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.phase_advance import reopen_phase

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            result = reopen_phase(db, masterplan_id=plan.id, phase_id=phase_id, user_id=user_id)
        except ValueError as exc:
            raise _refused(exc) from exc
        reopened = (result or {}).get("reopened") or {}
        _refined(db, plan.id, user_id,
                 [change("phase_reopened", phase_id, reopened.get("name"), "completed", "active")],
                 reason=body.reason if body else None)
        return result

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.phase.reopen",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id, "phase_id": phase_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


# ------------------------------
# STRATEGIES — how a phase gets done
# ------------------------------
# STRATEGY_LAYER_SPEC §5. A strategy is weeks or months, finishes with a verdict, and holds the
# hours-sized tasks. The lifecycle is proposed → active → concluded | abandoned | displaced,
# and `abandoned` (a result) is never collapsed into `displaced` (a choice). Every transition
# is a human verb; nothing here is inferred.


class StrategyCreateRequest(BaseModel):
    name: str
    phase_id: Optional[str] = None
    objective_id: Optional[str] = None
    description: Optional[str] = None
    origin: Optional[str] = "planned"
    reason: Optional[str] = _REASON


class StrategyVerdictRequest(BaseModel):
    outcome: Optional[str] = None     # conclude: worked | did_not_work | inconclusive
    note: Optional[str] = None
    reason: Optional[str] = _REASON   # defaults to the note: a verdict's note is its why


class StrategyMoveRequest(BaseModel):
    phase_id: Optional[str] = None
    reason: Optional[str] = _REASON


class StrategyObjectiveRequest(BaseModel):
    objective_id: Optional[str] = None   # null un-houses
    reason: Optional[str] = _REASON


class StrategyPromoteRequest(BaseModel):
    task_id: int
    objective_id: Optional[str] = None
    reason: Optional[str] = _REASON


class StrategyAttachRequest(BaseModel):
    task_ids: list[int]
    reason: Optional[str] = _REASON


async def _strategy_route(request, plan_id, user_id, db, route_name, input_payload, body_fn):
    """One shape for every strategy verb: owner check, the service call, 404/409 mapping."""
    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            result = body_fn(plan)
        except ValueError as exc:
            raise _refused(exc) from exc
        if result is None:
            raise HTTPException(
                status_code=404,
                detail={"error": "strategy_not_found", "message": "Strategy not found"},
            )
        return result

    result = await execute_with_pipeline(
        request=request, route_name=route_name, handler=handler, user_id=user_id,
        input_payload=input_payload, metadata={"db": db},
    )
    return _with_execution_envelope(result)


def _owned_strategy(db, plan_id: int, strategy_id: str):
    """A strategy id is only meaningful on its own plan; a stray id must not reach across."""
    from apps.masterplan.strategy_layer import PlanStrategy

    return (
        db.query(PlanStrategy)
        .filter(PlanStrategy.id == str(strategy_id), PlanStrategy.masterplan_id == int(plan_id))
        .first()
    )


def _status_changed(db, plan_id, user_id, kind, result, before, reason) -> None:
    """A strategy's lifecycle step, recorded only when its status actually moved."""
    if result and result.get("status") != before:
        _refined(db, plan_id, user_id,
                 [change(kind, result.get("id"), result.get("name"), before, result.get("status"))],
                 reason=reason)


def _phase_on_plan(db, plan_id: int, phase_id: str | None) -> None:
    from apps.masterplan.services import strategy_layer_service as layer

    if phase_id and not any(
        p["id"] == phase_id for p in layer.list_phases(db, masterplan_id=plan_id)
    ):
        raise ValueError(f"phase {phase_id} is not on plan {plan_id}")


@router.post("/{plan_id}/strategies")
@limiter.limit("30/minute")
async def create_strategy_route(
    request: Request, plan_id: int, body: StrategyCreateRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services import strategy_layer_service as layer

        _phase_on_plan(db, plan.id, body.phase_id)
        created = layer.create_strategy(
            db, user_id=user_id, masterplan_id=plan.id, name=body.name,
            phase_id=body.phase_id, objective_id=body.objective_id,
            description=body.description, origin=body.origin or "planned",
        )
        if created:
            _refined(db, plan.id, user_id, [change(
                "strategy_added", created.get("id"), created.get("name"), None,
                {"origin": created.get("origin"), "status": created.get("status"),
                 "objective": _named(db, "PlanObjective", created.get("objective_id")),
                 "phase": _named(db, "PlanPhase", created.get("phase_id"))},
            )], reason=body.reason)
        return created

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.create",
        {"plan_id": plan_id, "name": body.name}, act,
    )


@router.post("/{plan_id}/strategies/promote")
@limiter.limit("30/minute")
async def promote_task_route(
    request: Request, plan_id: int, body: StrategyPromoteRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    """A task that is really a strategy becomes one. The task row goes; its estimate is kept
    in the strategy's description."""
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services.phase_advance import promote_task_to_strategy

        result = promote_task_to_strategy(
            db, masterplan_id=plan.id, task_id=body.task_id, user_id=user_id,
            objective_id=body.objective_id,
        )
        strategy = (result or {}).get("strategy") or {}
        if strategy:
            _refined(db, plan.id, user_id, [change(
                "task_promoted", strategy.get("id"), strategy.get("name"),
                {"task_id": body.task_id}, {"strategy_id": strategy.get("id")},
            )], reason=body.reason)
        return result

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.promote",
        {"plan_id": plan_id, "task_id": body.task_id}, act,
    )


@router.post("/{plan_id}/strategies/{strategy_id}/start")
@limiter.limit("30/minute")
async def start_strategy_route(
    request: Request, plan_id: int, strategy_id: str,
    body: Optional[RefinementReasonRequest] = None,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services import strategy_layer_service as layer

        row = _owned_strategy(db, plan.id, strategy_id)
        if row is None:
            return None
        before = row.status
        result = layer.start_strategy(db, strategy_id=strategy_id)
        _status_changed(db, plan.id, user_id, "strategy_started", result, before,
                        body.reason if body else None)
        return result

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.start",
        {"plan_id": plan_id, "strategy_id": strategy_id}, act,
    )


@router.post("/{plan_id}/strategies/{strategy_id}/conclude")
@limiter.limit("30/minute")
async def conclude_strategy_route(
    request: Request, plan_id: int, strategy_id: str, body: StrategyVerdictRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    """Judge how it went: worked | did_not_work | inconclusive. Judged, never measured."""
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services import strategy_layer_service as layer

        if _owned_strategy(db, plan.id, strategy_id) is None:
            return None
        if not body.outcome:
            raise ValueError("concluding needs an outcome: worked, did_not_work or inconclusive")
        before = _owned_strategy(db, plan.id, strategy_id).status
        result = layer.conclude_strategy(
            db, strategy_id=strategy_id, outcome=body.outcome, note=body.note
        )
        _status_changed(db, plan.id, user_id, "strategy_concluded", result, before, body.reason or body.note)
        return result

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.conclude",
        {"plan_id": plan_id, "strategy_id": strategy_id, "outcome": body.outcome}, act,
    )


@router.post("/{plan_id}/strategies/{strategy_id}/abandon")
@limiter.limit("30/minute")
async def abandon_strategy_route(
    request: Request, plan_id: int, strategy_id: str, body: StrategyVerdictRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    """Tried it; it did not work. A RESULT. Incomplete tasks return to the plan; completed
    ones stay attached, so the record of work done is not destroyed."""
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services import strategy_layer_service as layer

        row = _owned_strategy(db, plan.id, strategy_id)
        if row is None:
            return None
        before = row.status
        result = layer.abandon_strategy(
            db, strategy_id=strategy_id, note=body.note, outcome=body.outcome
        )
        _status_changed(db, plan.id, user_id, "strategy_abandoned", result, before, body.reason or body.note)
        return result

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.abandon",
        {"plan_id": plan_id, "strategy_id": strategy_id}, act,
    )


@router.post("/{plan_id}/strategies/{strategy_id}/displace")
@limiter.limit("30/minute")
async def displace_strategy_route(
    request: Request, plan_id: int, strategy_id: str, body: StrategyVerdictRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    """Never tried; something else was done instead. A CHOICE: no outcome, ever."""
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services import strategy_layer_service as layer

        row = _owned_strategy(db, plan.id, strategy_id)
        if row is None:
            return None
        before = row.status
        result = layer.displace_strategy(db, strategy_id=strategy_id, note=body.note)
        _status_changed(db, plan.id, user_id, "strategy_displaced", result, before, body.reason or body.note)
        return result

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.displace",
        {"plan_id": plan_id, "strategy_id": strategy_id}, act,
    )


@router.post("/{plan_id}/strategies/{strategy_id}/objective")
@limiter.limit("30/minute")
async def set_strategy_objective_route(
    request: Request, plan_id: int, strategy_id: str, body: StrategyObjectiveRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    """Which objective the strategy serves. Ownership, not scheduling: rare, and the act that
    lets hours roll up to purpose."""
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services import strategy_layer_service as layer

        row = _owned_strategy(db, plan.id, strategy_id)
        if row is None:
            return None
        before = row.objective_id
        result = layer.set_strategy_objective(
            db, strategy_id=strategy_id, objective_id=body.objective_id
        )
        if result and (result.get("objective_id") or None) != (before or None):
            _refined(db, plan.id, user_id, [change(
                "strategy_objective_changed", strategy_id, result.get("name"),
                _named(db, "PlanObjective", before), _named(db, "PlanObjective", result.get("objective_id")),
            )], reason=body.reason)
        return result

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.objective",
        {"plan_id": plan_id, "strategy_id": strategy_id, "objective_id": body.objective_id}, act,
    )


@router.post("/{plan_id}/strategies/{strategy_id}/move")
@limiter.limit("30/minute")
async def move_strategy_route(
    request: Request, plan_id: int, strategy_id: str, body: StrategyMoveRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    """Reschedule to another phase. Ordinary replanning; its tasks follow it."""
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services import strategy_layer_service as layer
        from apps.masterplan.services.phase_advance import _dispatch_tasks, _tasks_for

        row = _owned_strategy(db, plan.id, strategy_id)
        if row is None:
            return None
        _phase_on_plan(db, plan.id, body.phase_id)
        before = row.phase_id
        moved = layer.move_strategy_to_phase(db, strategy_id=strategy_id, phase_id=body.phase_id)
        if body.phase_id:
            ids = [
                int(t["id"]) for t in _tasks_for(db, masterplan_id=plan.id, user_id=user_id)
                if str(t.get("strategy_id") or "") == strategy_id and t.get("id") is not None
            ]
            if ids:
                _dispatch_tasks(
                    db, "sys.v1.task.set_phase",
                    {"masterplan_id": plan.id, "phase_id": body.phase_id, "task_ids": ids},
                    user_id=user_id,
                )
        if moved and (moved.get("phase_id") or None) != (before or None):
            _refined(db, plan.id, user_id, [change(
                "strategy_phase_changed", strategy_id, moved.get("name"),
                _named(db, "PlanPhase", before), _named(db, "PlanPhase", moved.get("phase_id")),
            )], reason=body.reason)
        return moved

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.move",
        {"plan_id": plan_id, "strategy_id": strategy_id, "phase_id": body.phase_id}, act,
    )


@router.post("/{plan_id}/strategies/{strategy_id}/tasks")
@limiter.limit("30/minute")
async def attach_tasks_route(
    request: Request, plan_id: int, strategy_id: str, body: StrategyAttachRequest,
    db: Session = Depends(get_db), current_user: dict = Depends(get_current_user),
):
    """Attach existing tasks to a strategy. They move to the strategy's phase."""
    user_id = str(current_user["sub"])

    def act(plan):
        from apps.masterplan.services.phase_advance import _dispatch_tasks

        row = _owned_strategy(db, plan.id, strategy_id)
        if row is None:
            return None
        result = _dispatch_tasks(
            db, "sys.v1.task.set_strategy",
            {
                "masterplan_id": plan.id, "strategy_id": row.id,
                "phase_id": row.phase_id, "task_ids": body.task_ids,
            },
            user_id=user_id,
        ) or {"attached": 0}
        if body.task_ids:
            _refined(db, plan.id, user_id, [change(
                "tasks_attached", row.id, row.name, None, {"task_ids": list(body.task_ids)},
            )], reason=body.reason)
        return result

    return await _strategy_route(
        request, plan_id, user_id, db, "masterplan.strategy.attach_tasks",
        {"plan_id": plan_id, "strategy_id": strategy_id, "task_ids": body.task_ids}, act,
    )


@router.get("/{plan_id}/refinements")
@limiter.limit("60/minute")
async def list_refinements_route(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """What changed in the plan, why and what prompted it, newest first (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2)."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.plan_refinements import list_refinements

        plan = assert_masterplan_owned(db, plan_id, user_id)
        return {"masterplan_id": plan.id, "refinements": list_refinements(db, masterplan_id=plan.id)}

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.refinements",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


class RefineRequest(BaseModel):
    reason: str = Field(..., max_length=1000)
    changes: list[dict] = Field(..., max_length=50)
    trigger: Optional[str] = "owner"
    evidence: Optional[dict] = None
    # The agent's proposals this review accepts (§7.11): its trigger is then `agent`.
    proposal_ids: Optional[list[str]] = Field(None, max_length=10)


@router.post("/{plan_id}/refine")
@limiter.limit("20/minute")
async def refine_plan_route(
    request: Request,
    plan_id: int,
    body: RefineRequest,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """The review: several changes staged together and confirmed with one reason, recorded as one refinement
    (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2). Every change is checked against the plan before any applies."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.plan_refine import RefineRefused, refine

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            return refine(db, plan, user_id, reason=body.reason, changes=body.changes,
                          trigger=body.trigger or "owner", evidence=body.evidence, proposal_ids=body.proposal_ids)
        except RefineRefused as exc:
            raise HTTPException(
                status_code=409, detail={"error": "refine_refused", "message": str(exc)}
            ) from exc

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.refine",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id, "changes": len(body.changes)},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)


@router.post("/{plan_id}/revise")
@limiter.limit("10/minute")
async def revise_plan_route(
    request: Request,
    plan_id: int,
    db: Session = Depends(get_db),
    current_user: dict = Depends(get_current_user),
):
    """Open the Genesis session that revises this plan, seeded from it (MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3).
    Nothing about the plan changes here: the revise happens when that session is locked."""
    user_id = str(current_user["sub"])

    def handler(ctx):
        from apps.masterplan.services.masterplan_service import assert_masterplan_owned
        from apps.masterplan.services.plan_revise import ReviseRefused, session_payload, start_revise

        plan = assert_masterplan_owned(db, plan_id, user_id)
        try:
            return session_payload(start_revise(db, plan=plan, user_id=user_id))
        except ReviseRefused as exc:
            raise HTTPException(
                status_code=409, detail={"error": exc.error, "message": str(exc), **exc.detail}
            ) from exc

    result = await execute_with_pipeline(
        request=request,
        route_name="masterplan.revise",
        handler=handler,
        user_id=user_id,
        input_payload={"plan_id": plan_id},
        metadata={"db": db},
    )
    return _with_execution_envelope(result)
