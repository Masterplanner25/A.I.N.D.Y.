"""Tasks: who estimated (`estimate_source`) and the agent's own estimate (`agent_estimate_hours`)

SELF_TRUST_CALIBRATION_SPEC §5.5 (decisions taken 2026-12-24). Additive and guarded, like every app migration. An
existing estimate is recorded as the person's: nothing says otherwise.

Revision ID: st1estimates0001
Revises: wv2reads0001
Create Date: 2026-12-24
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "st1estimates0001"
down_revision: Union[str, None] = "wv2reads0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns() -> set[str]:
    return {c["name"] for c in inspect(op.get_bind()).get_columns("tasks")}


def upgrade() -> None:
    columns = _columns()
    if "estimate_source" not in columns:
        op.add_column("tasks", sa.Column("estimate_source", sa.String(8), nullable=True))
        op.execute("UPDATE tasks SET estimate_source = 'person' WHERE duration > 0")
    if "agent_estimate_hours" not in columns:
        op.add_column("tasks", sa.Column("agent_estimate_hours", sa.Float(), nullable=True))


def downgrade() -> None:
    columns = _columns()
    if "agent_estimate_hours" in columns:
        op.drop_column("tasks", "agent_estimate_hours")
    if "estimate_source" in columns:
        op.drop_column("tasks", "estimate_source")
