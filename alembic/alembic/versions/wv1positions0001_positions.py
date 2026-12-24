"""Worldview positions: what the person holds, and the passages that state it

WORLDVIEW_AND_KNOWLEDGE_SPEC phase A (decisions taken by the owner, 2026-12-23). Additive and guarded, like every app
migration.

Revision ID: wv1positions0001
Revises: cr1capacity0001
Create Date: 2026-12-23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "wv1positions0001"
down_revision: Union[str, None] = "cr1capacity0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    tables = set(inspect(op.get_bind()).get_table_names())
    if "positions" not in tables:
        op.create_table(
            "positions",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("statement", sa.Text(), nullable=False),
            sa.Column("position_key", sa.String(400), nullable=False),
            sa.Column("status", sa.String(16), nullable=False, server_default="proposed"),
            sa.Column("source", sa.String(16), nullable=False, server_default="stated"),
            sa.Column("first_stated", sa.Date(), nullable=True),
            sa.Column("last_developed", sa.Date(), nullable=True),
            sa.Column("decided_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_positions_user_id", "positions", ["user_id"])
        op.create_index("ix_positions_position_key", "positions", ["position_key"])
        op.create_index("ix_positions_status", "positions", ["status"])
    if "position_evidence" not in tables:
        op.create_table(
            "position_evidence",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("position_id", postgresql.UUID(as_uuid=True),
                      sa.ForeignKey("positions.id", ondelete="CASCADE"), nullable=False),
            sa.Column("memory_node_id", sa.String(), nullable=True),
            sa.Column("piece_url", sa.Text(), nullable=True),
            sa.Column("piece_title", sa.Text(), nullable=True),
            sa.Column("quote", sa.Text(), nullable=False),
            sa.Column("published_on", sa.Date(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_position_evidence_position_id", "position_evidence", ["position_id"])
        op.create_index("ix_position_evidence_memory_node_id", "position_evidence", ["memory_node_id"])


def downgrade() -> None:
    tables = set(inspect(op.get_bind()).get_table_names())
    if "position_evidence" in tables:
        op.drop_table("position_evidence")
    if "positions" in tables:
        op.drop_table("positions")
