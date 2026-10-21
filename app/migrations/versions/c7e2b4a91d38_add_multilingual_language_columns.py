"""add multilingual language columns

Revision ID: c7e2b4a91d38
Revises: 4b2cf6d78b86
Create Date: 2026-10-22 04:12:33.482910

"""
from typing import Any, Union
from collections.abc import Callable, Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql
from ai_language_tutor.domain.data_migrations import sentences_to_legacy_sentences, sentences_to_text_translation


# revision identifiers, used by Alembic.
revision: str = "c7e2b4a91d38"
down_revision: Union[str, Sequence[str], None] = "4b2cf6d78b86"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


JSON_TYPE = sa.JSON().with_variant(postgresql.JSONB(astext_type=sa.Text()), "postgresql")


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column(
        "decks",
        sa.Column("language", sa.String(), nullable=False, server_default="en"),
    )
    op.execute("UPDATE decks SET language = 'en' WHERE language IS NULL")

    op.add_column(
        "conversations",
        sa.Column("language", sa.String(), nullable=False, server_default="en"),
    )
    op.execute("UPDATE conversations SET language = 'en' WHERE language IS NULL")
    op.add_column("conversations", sa.Column("deck_id", sa.BigInteger(), nullable=True))
    op.create_index(op.f("ix_conversations_deck_id"), "conversations", ["deck_id"], unique=False)
    op.create_foreign_key(
        "fk_conversations_deck_id_decks",
        "conversations",
        "decks",
        ["deck_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.execute("UPDATE conversations SET deck_id = NULL WHERE deck_id IS NOT NULL")

    op.add_column(
        "users",
        sa.Column("support_language", sa.String(), nullable=False, server_default="ru"),
    )
    op.execute("UPDATE users SET support_language = 'ru' WHERE support_language IS NULL")

    op.add_column(
        "stories",
        sa.Column("language", sa.String(), nullable=False, server_default="en"),
    )
    op.add_column(
        "stories",
        sa.Column("translation_language", sa.String(), nullable=False, server_default="ru"),
    )

    op.add_column(
        "cards",
        sa.Column("translations", JSON_TYPE, nullable=False, server_default="{}"),
    )
    op.execute(
        "UPDATE cards SET translations = jsonb_build_object('ru', translation) WHERE translation IS NOT NULL"
    )
    op.drop_column("cards", "translation")

    _convert_stories_sentences(sentences_to_text_translation)


def downgrade() -> None:
    """Downgrade schema."""
    _convert_stories_sentences(sentences_to_legacy_sentences)

    op.add_column("cards", sa.Column("translation", sa.Text(), nullable=True))
    op.execute("UPDATE cards SET translation = translations ->> 'ru' WHERE translations ? 'ru'")
    op.drop_column("cards", "translations")

    op.drop_column("stories", "translation_language")
    op.drop_column("stories", "language")

    op.drop_column("users", "support_language")

    op.drop_constraint("fk_conversations_deck_id_decks", "conversations", type_="foreignkey")
    op.drop_index(op.f("ix_conversations_deck_id"), table_name="conversations")
    op.drop_column("conversations", "deck_id")
    op.drop_column("conversations", "language")

    op.drop_column("decks", "language")


def _convert_stories_sentences(converter: Callable[[Any], Any]) -> None:
    """Переписывает `stories.sentences` построчно, сохраняя неизвестные поля."""
    connection = op.get_bind()
    stories = sa.table("stories", sa.column("id", sa.String()), sa.column("sentences", JSON_TYPE))
    rows = connection.execute(sa.select(stories.c.id, stories.c.sentences)).fetchall()
    for row in rows:
        sentences = row.sentences
        if sentences is None:
            continue
        converted = converter(sentences)
        if converted == sentences:
            continue
        connection.execute(
            sa.update(stories).where(stories.c.id == row.id).values(sentences=converted)
        )
