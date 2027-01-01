"""Position challenges: later positions that push against earlier ones, asked of the person once

WORLDVIEW_AND_KNOWLEDGE_SPEC phase D. Additive and guarded, like every app migration. `challenges_checked_at` stays
NULL for existing positions, which is what makes the job work through the catalogue once.

Revision ID: wv3challenges0001
Revises: wm3themes0001
Create Date: 2027-01-01
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "wv3challenges0001"
down_revision: Union[str, None] = "wm3themes0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    if "challenges_checked_at" not in {c["name"] for c in inspector.get_columns("positions")}:
        op.add_column("positions", sa.Column("challenges_checked_at", sa.DateTime(timezone=True), nullable=True))
    if "position_challenges" in set(inspector.get_table_names()):
        return
    op.create_table(
        "position_challenges",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("earlier_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("positions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("later_id", postgresql.UUID(as_uuid=True),
                  sa.ForeignKey("positions.id", ondelete="CASCADE"), nullable=False),
        sa.Column("why", sa.Text(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="open"),
        sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("earlier_id", "later_id", name="uq_position_challenges_pair"),
    )
    for column in ("user_id", "earlier_id", "later_id", "status"):
        op.create_index(f"ix_position_challenges_{column}", "position_challenges", [column])


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    if "position_challenges" in set(inspector.get_table_names()):
        op.drop_table("position_challenges")
    if "challenges_checked_at" in {c["name"] for c in inspector.get_columns("positions")}:
        op.drop_column("positions", "challenges_checked_at")
