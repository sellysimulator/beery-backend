"""Add `game_configs.show_cost_leader`

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-03

A new visibility setting (`VisibilityConfig.show_cost_leader`, on by
default): players see which role has the lowest cost so far. A game stored
before this revision was played without it, so its rows are backfilled
`false`. The server default only fills them and is dropped again: the
timestamps are the schema's only server defaults.
"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "game_configs",
        sa.Column(
            "show_cost_leader",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
        ),
    )
    op.alter_column("game_configs", "show_cost_leader", server_default=None)


def downgrade() -> None:
    op.drop_column("game_configs", "show_cost_leader")
