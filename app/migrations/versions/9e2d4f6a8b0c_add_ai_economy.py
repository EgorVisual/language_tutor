"""add ai economy tables

Revision ID: 9e2d4f6a8b0c
Revises: a7c1e9d2f4b3
Create Date: 2026-12-09 00:00:00.000000

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "9e2d4f6a8b0c"
down_revision: str | Sequence[str] | None = "a7c1e9d2f4b3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "ai_usage",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("call_count", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id", "date", name="uq_ai_usage_user_date"),
    )
    op.create_index(op.f("ix_ai_usage_user_id"), "ai_usage", ["user_id"], unique=False)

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

    op.create_table(
        "ai_settings",
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("value", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
    ai_settings = sa.table(
        "ai_settings",
        sa.column("key", sa.String()),
        sa.column("value", sa.String()),
    )
    op.bulk_insert(
        ai_settings,
        [
            {"key": "sentence_grading_enabled", "value": "1"},
            {"key": "sentence_grading_daily_limit", "value": "50"},
            {"key": "sentence_grading_session_limit", "value": "25"},
        ],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("ai_settings")
    op.drop_table("llm_response_cache")
    op.drop_index(op.f("ix_ai_usage_user_id"), table_name="ai_usage")
    op.drop_table("ai_usage")
