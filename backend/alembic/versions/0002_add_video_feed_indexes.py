"""add video feed indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-06 04:44:42.281481

"""

from collections.abc import Sequence

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0002"
down_revision: str | Sequence[str] | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_index(
        "ix_videos_channel_new", "videos", ["channel_id", "published_at", "id"], unique=False
    )
    op.create_index("ix_videos_new", "videos", ["published_at", "id"], unique=False)
    op.create_index(
        "ix_videos_popular", "videos", ["view_count", "published_at", "id"], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_videos_popular", table_name="videos")
    op.drop_index("ix_videos_new", table_name="videos")
    op.drop_index("ix_videos_channel_new", table_name="videos")
