"""Revise lineage: a kept objective names the one it was carried from; a Genesis session names the plan it revises

MASTERPLAN_REFINE_VS_REVISE_SPEC §7.3 (owner, 2026-12-20). Two nullable columns. Additive and guarded, like every app
migration.

Revision ID: pr2revise0001
Revises: pr1refine0001
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "pr2revise0001"
down_revision: Union[str, None] = "pr1refine0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns(table: str) -> set[str]:
    return {c["name"] for c in inspect(op.get_bind()).get_columns(table)}


def _indexes(table: str) -> set[str]:
    return {i["name"] for i in inspect(op.get_bind()).get_indexes(table)}


def upgrade() -> None:
    if "carried_from_id" not in _columns("plan_objectives"):
        op.add_column(
            "plan_objectives",
            sa.Column("carried_from_id", sa.String(), sa.ForeignKey("plan_objectives.id"), nullable=True),
        )
    if "ix_plan_objectives_carried_from_id" not in _indexes("plan_objectives"):
        op.create_index("ix_plan_objectives_carried_from_id", "plan_objectives", ["carried_from_id"])
    if "revises_plan_id" not in _columns("genesis_sessions"):
        op.add_column(
            "genesis_sessions",
            sa.Column("revises_plan_id", sa.Integer(), sa.ForeignKey("master_plans.id"), nullable=True),
        )


def downgrade() -> None:
    if "revises_plan_id" in _columns("genesis_sessions"):
        op.drop_column("genesis_sessions", "revises_plan_id")
    if "ix_plan_objectives_carried_from_id" in _indexes("plan_objectives"):
        op.drop_index("ix_plan_objectives_carried_from_id", table_name="plan_objectives")
    if "carried_from_id" in _columns("plan_objectives"):
        op.drop_column("plan_objectives", "carried_from_id")
