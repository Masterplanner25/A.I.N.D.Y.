"""Plan refinements: what changed in the plan, why, and what prompted it

MASTERPLAN_REFINE_VS_REVISE_SPEC §7.2 (owner, 2026-12-20). An append-only record written by every move that changes
a plan in place. Additive and guarded, like every app migration.

Revision ID: pr1refine0001
Revises: gc1checkins0001
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "pr1refine0001"
down_revision: Union[str, None] = "gc1checkins0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "plan_refinements" in set(inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        "plan_refinements",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("masterplan_id", sa.Integer(), sa.ForeignKey("master_plans.id"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(8), nullable=False),
        sa.Column("trigger", sa.String(16), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("evidence", sa.JSON(), nullable=True),
        sa.Column("changes", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_plan_refinements_id", "plan_refinements", ["id"])
    op.create_index("ix_plan_refinements_masterplan_id", "plan_refinements", ["masterplan_id"])
    op.create_index("ix_plan_refinements_user_id", "plan_refinements", ["user_id"])


def downgrade() -> None:
    if "plan_refinements" in set(inspect(op.get_bind()).get_table_names()):
        op.drop_table("plan_refinements")
