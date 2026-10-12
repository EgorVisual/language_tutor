"""add translation to cards

Revision ID: 677d79293606
Revises: 84d7ab9a2888
Create Date: 2026-10-12 00:00:00.000000

"""
from typing import Union
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "677d79293606"
down_revision: Union[str, Sequence[str], None] = "84d7ab9a2888"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("cards", sa.Column("translation", sa.Text(), nullable=True))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("cards", "translation")
