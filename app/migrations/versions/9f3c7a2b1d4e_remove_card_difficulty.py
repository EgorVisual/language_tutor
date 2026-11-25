"""remove card difficulty

Revision ID: 9f3c7a2b1d4e
Revises: 548da36d3a8d
Create Date: 2026-11-25 20:00:00.000000

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "9f3c7a2b1d4e"
down_revision: str | Sequence[str] | None = "548da36d3a8d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column("cards", "difficulty")


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column("cards", sa.Column("difficulty", sa.Integer(), nullable=True))
