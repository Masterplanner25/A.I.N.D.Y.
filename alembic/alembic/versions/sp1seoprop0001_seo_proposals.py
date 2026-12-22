"""SEO proposals: an edit the agent suggests to a saved draft, for the owner to answer

AGENT_DOMAIN_ACCESS_SPEC §11.1 (owner, 2026-12-22): a new title, or a phrase to link to one of the owner's own pieces.
Additive and guarded, like every app migration.

Revision ID: sp1seoprop0001
Revises: pr3proposals0001
Create Date: 2026-12-22
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "sp1seoprop0001"
down_revision: Union[str, None] = "pr3proposals0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "seo_proposals" in set(inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        "seo_proposals",
        sa.Column("id", sa.String(), primary_key=True),
        sa.Column("draft_id", sa.String(), sa.ForeignKey("seo_drafts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("proposal_key", sa.String(400), nullable=False),
        sa.Column("change", sa.JSON(), nullable=False),
        sa.Column("why", sa.Text(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("replaced", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_seo_proposals_id", "seo_proposals", ["id"])
    op.create_index("ix_seo_proposals_draft_id", "seo_proposals", ["draft_id"])
    op.create_index("ix_seo_proposals_user_id", "seo_proposals", ["user_id"])
    op.create_index("ix_seo_proposals_proposal_key", "seo_proposals", ["proposal_key"])
    op.create_index("ix_seo_proposals_status", "seo_proposals", ["status"])


def downgrade() -> None:
    if "seo_proposals" in set(inspect(op.get_bind()).get_table_names()):
        op.drop_table("seo_proposals")
