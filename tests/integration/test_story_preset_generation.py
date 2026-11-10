from unittest.mock import Mock, AsyncMock

import pytest
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.story_preset import StoryPreset
from ai_language_tutor.services.stories.service import (
    StoryService,
    StoryPresetNotFoundError,
    StoryPresetLanguageMismatchError,
)
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.services.stories.generation.generator import GeneratedStory, GeneratedSentence
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository


async def _create_deck(session: AsyncSession, language: str = "en", user_id: str = "u1") -> int:
    result = await session.execute(Deck.__table__.insert().values(name="Stories", language=language, user_id=user_id))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _create_preset(
    session: AsyncSession,
    name: str,
    prompt: str,
    language: str = "en",
    is_system: bool = False,
    user_id: str | None = "u1",
) -> StoryPreset:
    preset = StoryPreset(
        name=name,
        prompt=prompt,
        language=language,
        is_system=is_system,
        user_id=user_id,
    )
    session.add(preset)
    await session.commit()
    await session.refresh(preset)
    return preset


def _build_service(session: AsyncSession, deck_id: int, deck_language: str = "en") -> tuple[StoryService, AsyncMock]:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=deck_id, language=deck_language)
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    generator = AsyncMock()
    generator.generate.return_value = GeneratedStory(
        title="The Lighthouse",
        sentences=[GeneratedSentence(text="A storm came.", translation="Пришла буря.")],
    )
    service = StoryService(
        story_repository=StoryRepository(session),
        card_repository=card_repo,
        deck_repository=deck_repo,
        preset_repository=StoryPresetRepository(session),
        generator=generator,
        card_service=Mock(),
        translator=AsyncMock(),
    )
    return service, generator


async def test_generate_with_preset_applies_instruction_and_saves_id(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        preset = await _create_preset(session, "Past tenses", "Use past tenses everywhere.")
        service, generator = _build_service(session, deck_id)

        result = await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)

        request = generator.generate.call_args.args[0]
        assert request.preset_instruction == "Use past tenses everywhere."
        assert result["preset_id"] == preset.id


async def test_generate_with_unknown_preset_returns_404(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        service, _ = _build_service(session, deck_id)

        with pytest.raises(StoryPresetNotFoundError):
            await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=999)


async def test_generate_with_foreign_preset_returns_404(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        preset = await _create_preset(session, "Foreign", "Prompt.", user_id="other-user")
        service, _ = _build_service(session, deck_id)

        with pytest.raises(StoryPresetNotFoundError):
            await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)


async def test_generate_with_preset_of_other_language_returns_422(
    session_maker: async_sessionmaker[AsyncSession],
) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        preset = await _create_preset(session, "Spanish focus", "Use subjunctive.", language="es")
        service, _ = _build_service(session, deck_id, deck_language="en")

        with pytest.raises(StoryPresetLanguageMismatchError):
            await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)


async def test_deleting_preset_nulls_story_reference(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await session.execute(text("PRAGMA foreign_keys = ON"))
        await session.execute(
            User.__table__.insert().values(id="u1", email="u1@example.com", password_hash="x")  # noqa: S106
        )
        await session.commit()
        deck_id = await _create_deck(session)
        preset = await _create_preset(session, "Past tenses", "Use past tenses.")
        service, _ = _build_service(session, deck_id)

        generated = await service.generate(deck_id, "u1", "medium", 3, "ru", preset_id=preset.id)
        story_id = generated["id"]

        repository = StoryPresetRepository(session)
        assert await repository.delete(preset.id) is True

        story_repository = StoryRepository(session)
        story = await story_repository.get_by_id(story_id)
        assert story is not None
        assert story.preset_id is None
