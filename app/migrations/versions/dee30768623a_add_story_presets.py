"""add story presets

Revision ID: dee30768623a
Revises: cdd7cf5ad4c0
Create Date: 2026-11-05 22:20:52.479316

"""

from datetime import datetime, timezone
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "dee30768623a"
down_revision: str | Sequence[str] | None = "cdd7cf5ad4c0"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


SYSTEM_PRESET_LANGUAGES = ("de", "en", "es", "fr", "it", "ja", "ru")

SYSTEM_PRESETS = (
    (
        "Past tenses",
        "Use past tenses throughout: past simple for the main sequence of events, "
        "past continuous for background actions and atmosphere, and past perfect for events "
        "that happened earlier in the timeline.",
    ),
    (
        "Present tenses",
        "Use present tenses throughout: present simple for facts and routines, "
        "present continuous for actions in progress, and present perfect for past actions "
        "with present relevance.",
    ),
    (
        "Future forms",
        "Use future forms throughout: will for predictions and decisions, going to for plans, "
        "and present continuous for fixed arrangements.",
    ),
    (
        "Conditionals",
        "Use conditionals where natural: zero conditional for general truths, "
        "first conditional for real future possibilities, and second conditional for imagined situations.",
    ),
    (
        "Passive voice",
        "Use the passive voice in several tenses where the action matters more than the doer, "
        "keeping the text natural and varied.",
    ),
    (
        "Reported speech",
        "Use reported speech when characters talk about what someone else said, "
        "with correct backshifting of tenses and varied reporting verbs.",
    ),
)


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "story_presets",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("language", sa.String(), nullable=False),
        sa.Column("is_system", sa.Boolean(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_story_presets_language"), "story_presets", ["language"], unique=False)
    op.create_index(op.f("ix_story_presets_user_id"), "story_presets", ["user_id"], unique=False)
    op.add_column("stories", sa.Column("preset_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_stories_preset_id_story_presets",
        "stories",
        "story_presets",
        ["preset_id"],
        ["id"],
        ondelete="SET NULL",
    )

    now = datetime.now(timezone.utc)
    preset_table = sa.table(
        "story_presets",
        sa.column("name", sa.String()),
        sa.column("prompt", sa.Text()),
        sa.column("language", sa.String()),
        sa.column("is_system", sa.Boolean()),
        sa.column("user_id", sa.String()),
        sa.column("created_at", sa.DateTime(timezone=True)),
        sa.column("updated_at", sa.DateTime(timezone=True)),
    )
    rows = [
        {
            "name": name,
            "prompt": prompt,
            "language": language,
            "is_system": True,
            "user_id": None,
            "created_at": now,
            "updated_at": now,
        }
        for language in SYSTEM_PRESET_LANGUAGES
        for name, prompt in SYSTEM_PRESETS
    ]
    op.bulk_insert(preset_table, rows)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_constraint("fk_stories_preset_id_story_presets", "stories", type_="foreignkey")
    op.drop_column("stories", "preset_id")
    op.drop_index(op.f("ix_story_presets_user_id"), table_name="story_presets")
    op.drop_index(op.f("ix_story_presets_language"), table_name="story_presets")
    op.drop_table("story_presets")
