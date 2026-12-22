"""Plan proposals: a change the agent suggests, for the owner to answer

MASTERPLAN_REFINE_VS_REVISE_SPEC §7.11, step (d) (owner, 2026-12-21). The agent proposes a new strategy or a strategy
concluded; accepting one opens the review with it staged. Additive and guarded, like every app migration.

Revision ID: pr3proposals0001
Revises: pr2revise0001
Create Date: 2026-12-21
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "pr3proposals0001"
down_revision: Union[str, None] = "pr2revise0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "plan_proposals" in set(inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        "plan_proposals",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("masterplan_id", sa.Integer(), sa.ForeignKey("master_plans.id"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("proposal_key", sa.String(400), nullable=False),
        sa.Column("change", sa.JSON(), nullable=False),
        sa.Column("why", sa.Text(), nullable=False),
        sa.Column("evidence", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("refinement_id", sa.String(), sa.ForeignKey("plan_refinements.id"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_plan_proposals_id", "plan_proposals", ["id"])
    op.create_index("ix_plan_proposals_masterplan_id", "plan_proposals", ["masterplan_id"])
    op.create_index("ix_plan_proposals_user_id", "plan_proposals", ["user_id"])
    op.create_index("ix_plan_proposals_proposal_key", "plan_proposals", ["proposal_key"])
    op.create_index("ix_plan_proposals_status", "plan_proposals", ["status"])


def downgrade() -> None:
    if "plan_proposals" in set(inspect(op.get_bind()).get_table_names()):
        op.drop_table("plan_proposals")
