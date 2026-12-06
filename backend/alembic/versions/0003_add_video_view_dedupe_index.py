"""add video view dedupe index

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-06 04:56:42.115782

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003"
down_revision: str | Sequence[str] | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        "ix_video_views_dedupe",
        "video_views",
        ["video_id", "viewer_hash", "created_at"],
        unique=False,
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_video_views_dedupe", table_name="video_views")
