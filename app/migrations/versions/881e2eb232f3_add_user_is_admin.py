"""add user is_admin

Revision ID: 881e2eb232f3
Revises: dee30768623a
Create Date: 2026-11-07 22:12:17.967503

"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "881e2eb232f3"
down_revision: str | Sequence[str] | None = "dee30768623a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column("users", sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.text("false")))


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_column("users", "is_admin")
