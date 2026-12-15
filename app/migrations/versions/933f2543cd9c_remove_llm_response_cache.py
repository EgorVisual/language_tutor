"""remove llm_response_cache

Revision ID: 933f2543cd9c
Revises: 9e2d4f6a8b0c
Create Date: 2026-12-14 22:50:03.804788

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "933f2543cd9c"
down_revision: str | Sequence[str] | None = "9e2d4f6a8b0c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_table("llm_response_cache")


def downgrade() -> None:
    """Downgrade schema."""
    op.create_table(
        "llm_response_cache",
        sa.Column("cache_key", sa.String(), nullable=False),
        sa.Column(
            "payload",
            sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("cache_key"),
    )
