"""Worldview reads: which published pieces have been read for positions, and what each read spent

WORLDVIEW_AND_KNOWLEDGE_SPEC phase B. Additive and guarded, like every app migration.

Revision ID: wv2reads0001
Revises: wv1positions0001
Create Date: 2026-12-24
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "wv2reads0001"
down_revision: Union[str, None] = "wv1positions0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "worldview_reads" in set(inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        "worldview_reads",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("piece_key", sa.String(128), nullable=False),
        sa.Column("piece_title", sa.Text(), nullable=True),
        sa.Column("found", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("kept", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("model", sa.String(64), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("read_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "piece_key", name="uq_worldview_reads_user_piece"),
    )
    op.create_index("ix_worldview_reads_user_id", "worldview_reads", ["user_id"])


def downgrade() -> None:
    if "worldview_reads" in set(inspect(op.get_bind()).get_table_names()):
        op.drop_table("worldview_reads")
