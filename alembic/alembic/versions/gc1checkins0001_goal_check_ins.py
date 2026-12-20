"""Goal check-ins: the person records an anchor goal's amount, weekly or monthly

GOALS_LAYER_SPEC §11.2 (owner, 2026-12-20). Revenue reaches A.I.N.D.Y. only when the owner enters it: lead-finding is
parked and Freelance has never held a row. `goal_check_ins` holds the amounts (earned or lost since the last one, so
an amount may be negative); two nullable columns on `goals` hold the cadence and the period last reminded about.
Additive and guarded, like every app migration.

Revision ID: gc1checkins0001
Revises: rc1driver0001
Create Date: 2026-12-20
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from sqlalchemy.dialects import postgresql

revision: str = "gc1checkins0001"
down_revision: Union[str, None] = "rc1driver0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

_GOAL_COLUMNS = (
    ("check_in_cadence", sa.String(16)),
    ("check_in_reminded_for", sa.String(16)),
)


def upgrade() -> None:
    inspector = inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "goals" in tables:
        existing = {c["name"] for c in inspector.get_columns("goals")}
        for name, type_ in _GOAL_COLUMNS:
            if name not in existing:
                op.add_column("goals", sa.Column(name, type_, nullable=True))
    if "goal_check_ins" not in tables:
        op.create_table(
            "goal_check_ins",
            sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
            sa.Column("goal_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("goals.id", ondelete="CASCADE"),
                      nullable=False),
            sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("amount", sa.Float(), nullable=False),
            sa.Column("recorded_on", sa.Date(), nullable=False),
            sa.Column("note", sa.Text(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_goal_check_ins_goal_id", "goal_check_ins", ["goal_id"])
        op.create_index("ix_goal_check_ins_user_id", "goal_check_ins", ["user_id"])


def downgrade() -> None:
    inspector = inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "goal_check_ins" in tables:
        op.drop_table("goal_check_ins")
    if "goals" in tables:
        existing = {c["name"] for c in inspector.get_columns("goals")}
        for name, _ in reversed(_GOAL_COLUMNS):
            if name in existing:
                op.drop_column("goals", name)
