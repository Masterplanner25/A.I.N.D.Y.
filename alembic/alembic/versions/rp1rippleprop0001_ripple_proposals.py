"""RippleTrace proposals: a change the agent suggests about the owner's pieces, for the owner to answer

AGENT_DOMAIN_ACCESS_SPEC §11.2 (owner, 2026-12-22): a link to add, share drafts for an older piece, a citation to
check. Additive and guarded, like every app migration.

Revision ID: rp1rippleprop0001
Revises: sp1seoprop0001
Create Date: 2026-12-22
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "rp1rippleprop0001"
down_revision: Union[str, None] = "sp1seoprop0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "ripple_proposals" in set(inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        "ripple_proposals",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("drop_point_id", sa.String(), sa.ForeignKey("drop_points.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("proposal_key", sa.String(600), nullable=False),
        sa.Column("change", sa.JSON(), nullable=False),
        sa.Column("why", sa.Text(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("result", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_ripple_proposals_id", "ripple_proposals", ["id"])
    op.create_index("ix_ripple_proposals_user_id", "ripple_proposals", ["user_id"])
    op.create_index("ix_ripple_proposals_drop_point_id", "ripple_proposals", ["drop_point_id"])
    op.create_index("ix_ripple_proposals_proposal_key", "ripple_proposals", ["proposal_key"])
    op.create_index("ix_ripple_proposals_status", "ripple_proposals", ["status"])


def downgrade() -> None:
    if "ripple_proposals" in set(inspect(op.get_bind()).get_table_names()):
        op.drop_table("ripple_proposals")
