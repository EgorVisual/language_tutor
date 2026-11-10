from unittest.mock import Mock, AsyncMock

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.services.stories.service import StoryService
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.services.stories.generation.generator import (
    GeneratedStory,
    GeneratedSentence,
)
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository


def build_service(session: AsyncSession, deck_id: int) -> StoryService:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=deck_id, language="en")
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    generator = AsyncMock()
    generator.generate.return_value = GeneratedStory(
        title="The Lighthouse",
        sentences=[GeneratedSentence(text="A storm came.", translation="Пришла буря.")],
    )
    return StoryService(
        story_repository=StoryRepository(session),
        card_repository=card_repo,
        deck_repository=deck_repo,
        preset_repository=StoryPresetRepository(session),
        generator=generator,
        card_service=Mock(),
        translator=AsyncMock(),
    )


async def create_deck(session: AsyncSession) -> int:
    result = await session.execute(Deck.__table__.insert().values(name="Stories", language="en", user_id="u1"))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def test_generated_genre_is_saved_listed_and_returned(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await create_deck(session)
        service = build_service(session, deck_id)

        generated = await service.generate(deck_id, "u1", "medium", 3, "ru", genre="fantasy")
        story_id = generated["id"]

        assert generated["genre"] == "fantasy"
        assert generated["genre_custom"] is None
        assert (await service.list_stories(deck_id, "u1"))[0]["genre"] == "fantasy"
        fetched = await service.get_story(story_id, "u1")
        assert fetched is not None
        assert fetched["genre"] == "fantasy"


async def test_custom_genre_is_saved_with_its_text(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await create_deck(session)
        service = build_service(session, deck_id)

        generated = await service.generate(deck_id, "u1", "medium", 3, "ru", genre="custom", genre_custom="pirates")

        assert generated["genre"] == "custom"
        assert generated["genre_custom"] == "pirates"
        summary = (await service.list_stories(deck_id, "u1"))[0]
        assert summary["genre"] == "custom"
        assert summary["genre_custom"] == "pirates"


async def test_legacy_story_without_genre_maps_to_none(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await create_deck(session)
        repository = StoryRepository(session)
        story = await repository.create(
            deck_id=deck_id,
            title="Old Story",
            size="medium",
            level=3,
            sentences=[{"text": "Hi.", "translation": "Привет."}],
            target_words=[],
            language="en",
            translation_language="ru",
        )
        service = build_service(session, deck_id)

        summary = (await service.list_stories(deck_id, "u1"))[0]

        assert story.genre is None
        assert summary["id"] == story.id
        assert summary["genre"] is None
        assert summary["genre_custom"] is None
