from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

from sqlalchemy import select
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.story import Story
from ai_language_tutor.domain.activity import ActivityEvent
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.stories.service import StoryService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.services.cards.utils.scheduler import Grade
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.story_repository import StoryRepository


async def _seed_user_and_deck(session: AsyncSession, user_id: str = "user-1") -> int:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()
    deck = Deck(user_id=user_id, name="Deck")
    session.add(deck)
    await session.commit()
    return deck.id  # type: ignore[no-any-return]


async def _seed_card(session: AsyncSession, deck_id: int) -> int:
    card = Card(front="alpha", back="a", deck_id=deck_id, due_at=datetime.now(timezone.utc))
    session.add(card)
    await session.commit()
    return card.id  # type: ignore[no-any-return]


async def _events(session: AsyncSession, user_id: str) -> list[ActivityEvent]:
    return list((await session.execute(select(ActivityEvent).where(ActivityEvent.user_id == user_id))).scalars().all())


async def test_review_card_records_card_review_event(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _seed_user_and_deck(session)
        card_id = await _seed_card(session, deck_id)

        service = CardService(
            repository=CardRepository(session),
            gamification_service=GamificationService(session),
            activity_log_service=ActivityLogService(session),
        )

        result = await service.review_card(card_id, "user-1", Grade.GOOD)

        assert result is not None
        assert result["grade"] == "good"
        events = await _events(session, "user-1")
        assert len(events) == 1
        assert events[0].event_type == "card_review"
        assert events[0].entity_id == str(card_id)
        assert events[0].payload == {"grade": "good"}


async def test_review_card_again_is_recorded(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _seed_user_and_deck(session)
        card_id = await _seed_card(session, deck_id)

        service = CardService(
            repository=CardRepository(session),
            activity_log_service=ActivityLogService(session),
        )

        result = await service.review_card(card_id, "user-1", Grade.AGAIN)

        assert result is not None
        assert result["xp_gained"] == 0
        events = await _events(session, "user-1")
        assert len(events) == 1
        assert events[0].payload == {"grade": "again"}


async def test_card_review_succeeds_when_activity_log_fails(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _seed_user_and_deck(session)
        card_id = await _seed_card(session, deck_id)

        broken_engine = create_async_engine("sqlite+aiosqlite://", poolclass=StaticPool)
        broken_session = async_sessionmaker(broken_engine, expire_on_commit=False)()
        service = CardService(
            repository=CardRepository(session),
            activity_log_service=ActivityLogService(broken_session),
        )

        result = await service.review_card(card_id, "user-1", Grade.AGAIN)

        assert result is not None
        assert result["grade"] == "again"
        await broken_session.close()
        await broken_engine.dispose()


async def test_complete_story_records_story_read_event(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _seed_user_and_deck(session)
        story = Story(
            deck_id=deck_id,
            title="Story",
            size="small",
            level=1,
            sentences=[],
            target_words=[],
            language="en",
            translation_language="ru",
        )
        session.add(story)
        await session.commit()
        story_id = story.id

        service = StoryService(
            story_repository=StoryRepository(session),
            card_repository=AsyncMock(),
            deck_repository=AsyncMock(),
            preset_repository=AsyncMock(),
            generator=AsyncMock(),
            card_service=Mock(),
            translator=AsyncMock(),
            gamification_service=GamificationService(session),
            activity_log_service=ActivityLogService(session),
        )

        result = await service.complete_story(story_id, "user-1")

        assert result is not None
        events = await _events(session, "user-1")
        assert len(events) == 1
        assert events[0].event_type == "story_read"
        assert events[0].entity_id == story_id
