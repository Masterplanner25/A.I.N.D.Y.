"""Capacity declarations: the person's dated readings of balance and monthly outgoings

CAPACITY_AND_RUNWAY_SPEC phase 1 (decisions taken by the owner, 2026-12-23). Append-only; runway is derived on read and
never stored. Additive and guarded, like every app migration.

Revision ID: cr1capacity0001
Revises: rp1rippleprop0001
Create Date: 2026-12-23
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "cr1capacity0001"
down_revision: Union[str, None] = "rp1rippleprop0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    if "capacity_declarations" in set(inspect(op.get_bind()).get_table_names()):
        return
    op.create_table(
        "capacity_declarations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("liquid_balance", sa.Float(), nullable=False),
        sa.Column("monthly_burn", sa.Float(), nullable=False),
        sa.Column("currency", sa.String(3), nullable=False, server_default="USD"),
        sa.Column("scope", sa.String(16), nullable=False, server_default="combined"),
        sa.Column("as_of", sa.Date(), nullable=False),
        sa.Column("source", sa.String(16), nullable=False, server_default="declared"),
        sa.Column("note", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_capacity_declarations_user_id", "capacity_declarations", ["user_id"])


def downgrade() -> None:
    if "capacity_declarations" in set(inspect(op.get_bind()).get_table_names()):
        op.drop_table("capacity_declarations")
