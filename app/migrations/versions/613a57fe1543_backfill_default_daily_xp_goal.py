"""backfill default daily xp goal

Revision ID: 613a57fe1543
Revises: f4bc45c4035f
Create Date: 2026-11-08 23:01:39.890910

"""

from typing import Union
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "613a57fe1543"
down_revision: Union[str, Sequence[str], None] = "f4bc45c4035f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.execute(sa.text("UPDATE users SET daily_xp_goal = 20 WHERE daily_xp_goal IS NULL"))


def downgrade() -> None:
    """Downgrade schema."""
