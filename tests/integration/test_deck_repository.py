from datetime import datetime, timezone

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


async def test_fetch_with_stats_counts_untranslated_cards(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        deck = Deck(user_id="u1", name="D")
        session.add(deck)
        await session.flush()
        session.add_all(
            [
                Card(front="a", back="1", deck_id=deck.id, translations={"ru": "раз"}),
                Card(front="b", back="2", deck_id=deck.id, translations={}),
                Card(front="c", back="3", deck_id=deck.id, translations={"en": "three"}),
            ]
        )
        await session.commit()

        stats = await DeckRepository(session).fetch_with_stats("u1", datetime.now(timezone.utc), "ru")

        assert len(stats) == 1
        _deck, total, _due, untranslated = stats[0]
        assert total == 3
        assert untranslated == 2
