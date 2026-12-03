"""make_card_back_nullable

Revision ID: a7c1e9d2f4b3
Revises: c8f995c0dee3
Create Date: 2026-12-03 00:00:00.000000

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "a7c1e9d2f4b3"
down_revision: str | Sequence[str] | None = "c8f995c0dee3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column("cards", "back", existing_type=sa.Text(), nullable=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column("cards", "back", existing_type=sa.Text(), nullable=False)
