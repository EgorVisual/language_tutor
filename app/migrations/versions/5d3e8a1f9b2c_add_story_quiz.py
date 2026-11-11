"""add story quiz

Revision ID: 5d3e8a1f9b2c
Revises: fa2e5cd718c2
Create Date: 2026-11-11 22:30:00.000000

"""

from typing import Union
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = "5d3e8a1f9b2c"
down_revision: Union[str, Sequence[str], None] = "fa2e5cd718c2"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    json_type = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")
    op.add_column(
        "stories",
        sa.Column("questions", json_type, nullable=False, server_default=sa.text("'[]'::jsonb")),
    )
    op.add_column("stories", sa.Column("status", sa.String(), nullable=True))

    op.create_table(
        "story_quiz_question_count",
        sa.Column("size", sa.String(), nullable=False),
        sa.Column("value", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("size"),
    )
    story_quiz_question_count = sa.table(
        "story_quiz_question_count",
        sa.column("size", sa.String()),
        sa.column("value", sa.Integer()),
    )
    op.bulk_insert(
        story_quiz_question_count,
        [
            {"size": "small", "value": 5},
            {"size": "medium", "value": 10},
            {"size": "large", "value": 15},
        ],
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table("story_quiz_question_count")
    op.drop_column("stories", "status")
    op.drop_column("stories", "questions")
