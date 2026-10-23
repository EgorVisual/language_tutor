"""add story genre columns

Revision ID: cdd7cf5ad4c0
Revises: c7e2b4a91d38
Create Date: 2026-10-23 23:11:29.045675

"""
from typing import Union
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "cdd7cf5ad4c0"
down_revision: Union[str, Sequence[str], None] = "c7e2b4a91d38"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("stories", sa.Column("genre", sa.String(), nullable=True))
    op.add_column("stories", sa.Column("genre_custom", sa.String(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("stories", "genre_custom")
    op.drop_column("stories", "genre")
