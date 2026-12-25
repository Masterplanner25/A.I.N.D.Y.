"""Drop points: the publisher's tags kept apart (`declared_themes`), and where `core_themes` came from

WORK_MODEL_SPEC §11.2 and §12 decision 3 (taken 2026-12-25): a piece's themes come from its stored text, and the
tags the author typed are kept as declared, not as the themes (RIPPLETRACE_CONTENT_REPRESENTATION_SPEC §6.3).

The tags were never stored, only used as the themes. DEV and Medium feeds carry them and Substack's do not: on the
owner's 2026-12-25 catalogue none of the 181 DEV and Medium themes was reproducible from the title, and every one
read as a tag list (`artificialintelligen`, `smallbusiness`). So a DEV or Medium row's current themes are recorded
as declared. `themes_source` stays NULL, which makes the archive job derive the themes from text on its next tick.

Revision ID: wm3themes0001
Revises: st1estimates0001
Create Date: 2026-12-25
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision: str = "wm3themes0001"
down_revision: Union[str, None] = "st1estimates0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _columns() -> set[str]:
    return {c["name"] for c in inspect(op.get_bind()).get_columns("drop_points")}


def upgrade() -> None:
    columns = _columns()
    if "declared_themes" not in columns:
        op.add_column("drop_points", sa.Column("declared_themes", sa.Text(), nullable=True))
        op.execute(
            "UPDATE drop_points SET declared_themes = core_themes "
            "WHERE platform IN ('DEV', 'Medium') AND core_themes IS NOT NULL AND core_themes <> ''"
        )
    if "themes_source" not in columns:
        op.add_column("drop_points", sa.Column("themes_source", sa.String(8), nullable=True))


def downgrade() -> None:
    columns = _columns()
    if "themes_source" in columns:
        op.drop_column("drop_points", "themes_source")
    if "declared_themes" in columns:
        op.drop_column("drop_points", "declared_themes")
