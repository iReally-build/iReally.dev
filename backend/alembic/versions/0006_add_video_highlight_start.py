"""add video highlight start

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-06 20:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006"
down_revision: str | Sequence[str] | None = "0005"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    # No default on purpose: NULL means the creator has not set a highlight.
    op.add_column("videos", sa.Column("highlight_start_seconds", sa.Integer(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("videos", "highlight_start_seconds")
