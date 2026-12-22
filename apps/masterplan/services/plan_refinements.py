"""Record and read a plan's refinements (`MASTERPLAN_REFINE_VS_REVISE_SPEC` §7.2).

Every move that changes a plan in place calls `record` after the move succeeds. The move's own service has committed
by then, so a record that fails to write cannot undo it; the failure is logged and the move's result still returns.
That is the honest outcome: the change happened, and the record of it is what is missing.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.orm import Session

from apps.masterplan.plan_refinements import KIND_REFINE, TRIGGERS, PlanRefinement

logger = logging.getLogger(__name__)

REASON_MAX = 1000
LIST_LIMIT = 100


def change(kind: str, target_id: Any, label: str | None = None, before: Any = None, after: Any = None) -> dict:
    """One change in a refinement. `label` names the target so the record reads without joins."""
    return {
        "kind": kind,
        "target_id": None if target_id is None else str(target_id),
        "label": label,
        "from": before,
        "to": after,
    }


def clean_reason(reason: str | None) -> str | None:
    text = (reason or "").strip()
    return text[:REASON_MAX] or None


def serialize(row: PlanRefinement) -> dict[str, Any]:
    return {
        "id": row.id,
        "masterplan_id": row.masterplan_id,
        "kind": row.kind,
        "trigger": row.trigger,
        "reason": row.reason,
        "evidence": row.evidence or None,
        "changes": list(row.changes or []),
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def record(
    db: Session,
    *,
    masterplan_id: int,
    user_id: Any,
    changes: list[dict],
    trigger: str = "owner",
    reason: str | None = None,
    evidence: dict | None = None,
    kind: str = KIND_REFINE,
) -> dict[str, Any] | None:
    """Append one refinement. Returns it, or None when it could not be written (logged, never raised)."""
    if trigger not in TRIGGERS:
        raise ValueError(f"unknown refinement trigger: {trigger}")
    if not changes:
        return None
    try:
        from AINDY.platform_layer.user_ids import parse_user_id

        row = PlanRefinement(
            masterplan_id=int(masterplan_id),
            user_id=parse_user_id(user_id),
            kind=kind,
            trigger=trigger,
            reason=clean_reason(reason),
            evidence=evidence or None,
            changes=changes,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return serialize(row)
    except Exception:
        db.rollback()
        logger.warning(
            "plan_refinement_record_failed masterplan_id=%s kinds=%s",
            masterplan_id, [c.get("kind") for c in changes], exc_info=True,
        )
        return None


def list_refinements(db: Session, *, masterplan_id: int, limit: int = LIST_LIMIT) -> list[dict[str, Any]]:
    """Newest first."""
    rows = (
        db.query(PlanRefinement)
        .filter(PlanRefinement.masterplan_id == int(masterplan_id))
        .order_by(PlanRefinement.created_at.desc(), PlanRefinement.id.desc())
        .limit(max(1, min(int(limit), LIST_LIMIT)))
        .all()
    )
    return [serialize(r) for r in rows]
