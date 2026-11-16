"""add story generation settings

Revision ID: 548da36d3a8d
Revises: 5d3e8a1f9b2c
Create Date: 2026-11-16 22:08:28.894853

"""

from typing import Union
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "548da36d3a8d"
down_revision: Union[str, Sequence[str], None] = "5d3e8a1f9b2c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "story_generation_settings",
        sa.Column("key", sa.String(), nullable=False),
        sa.Column("value", sa.String(), nullable=False),
        sa.PrimaryKeyConstraint("key"),
    )
    story_generation_settings = sa.table(
        "story_generation_settings",
        sa.column("key", sa.String()),
        sa.column("value", sa.String()),
    )
    op.bulk_insert(
        story_generation_settings,
        [
            {"key": "validation_attempts", "value": "2"},
            {"key": "temperature", "value": "0.9"},
            {"key": "word_quota_small", "value": "5"},
            {"key": "word_quota_medium", "value": "10"},
            {"key": "word_quota_large", "value": "15"},
            {"key": "size_min_words_small", "value": "150"},
            {"key": "size_max_words_small", "value": "200"},
            {"key": "size_sentences_min_small", "value": "10"},
            {"key": "size_sentences_max_small", "value": "15"},
            {"key": "size_min_words_medium", "value": "350"},
            {"key": "size_max_words_medium", "value": "400"},
            {"key": "size_sentences_min_medium", "value": "25"},
            {"key": "size_sentences_max_medium", "value": "30"},
            {"key": "size_min_words_large", "value": "700"},
            {"key": "size_max_words_large", "value": "800"},
            {"key": "size_sentences_min_large", "value": "45"},
            {"key": "size_sentences_max_large", "value": "55"},
        ],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("story_generation_settings")
