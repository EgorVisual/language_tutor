from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.story.model import StoryGenerationConfig
from ai_language_tutor.services.stories.service import (
    StoryService,
    StoryGenerationError,
    StoryDeckNotFoundError,
)
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.services.stories.generation.variety import GENRE_PROMPTS
from ai_language_tutor.services.stories.generation.generator import (
    GeneratedStory,
    GeneratedSentence,
)


def build_service(
    deck_repo: AsyncMock | None = None,
    card_repo: AsyncMock | None = None,
    story_repo: AsyncMock | None = None,
    preset_repo: AsyncMock | None = None,
    generator: AsyncMock | None = None,
    card_service: Mock | None = None,
    translator: AsyncMock | None = None,
    generation_settings_repository: AsyncMock | None = None,
) -> StoryService:
    return StoryService(
        story_repository=story_repo or AsyncMock(),
        card_repository=card_repo or AsyncMock(),
        deck_repository=deck_repo or AsyncMock(),
        preset_repository=preset_repo or AsyncMock(),
        generator=generator or AsyncMock(),
        card_service=card_service or Mock(),
        translator=translator or AsyncMock(),
        generation_settings_repository=generation_settings_repository,
    )


def make_story_mock() -> Mock:
    story = Mock()
    story.id = "s1"
    story.deck_id = 5
    story.title = "Title"
    story.size = "medium"
    story.level = 3
    story.sentences = [{"text": "Hi.", "translation": "Привет."}]
    story.language = "en"
    story.translation_language = "ru"
    story.genre = "fantasy"
    story.genre_custom = None
    story.preset_id = None
    story.target_words = []
    story.questions = []
    story.status = None
    story.created_at = datetime(2025, 1, 1, tzinfo=timezone.utc)
    return story


async def test_generate_raises_when_deck_missing() -> None:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = None
    service = build_service(deck_repo=deck_repo)

    with pytest.raises(StoryDeckNotFoundError):
        await service.generate(99, "u1", "medium", 3, "ru")


async def test_generate_raises_when_generator_returns_none() -> None:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    generator = AsyncMock()
    generator.generate.return_value = None
    service = build_service(deck_repo=deck_repo, card_repo=card_repo, generator=generator)

    with pytest.raises(StoryGenerationError):
        await service.generate(1, "u1", "medium", 3, "ru")


async def test_generate_builds_request_and_saves_story() -> None:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    story_repo = AsyncMock()
    story_repo.fetch_recent_titles.return_value = ["Old Story"]
    story_repo.create.return_value = make_story_mock()
    generator = AsyncMock()
    generator.generate.return_value = GeneratedStory(
        title="New Story",
        sentences=[GeneratedSentence(text="Hi.", translation="Привет.")],
    )
    service = build_service(
        deck_repo=deck_repo,
        card_repo=card_repo,
        story_repo=story_repo,
        generator=generator,
    )

    result = await service.generate(1, "u1", "medium", 3, "ru")

    assert result["id"] == "s1"
    assert result["validation"]["passed"] is False
    request = generator.generate.call_args.args[0]
    assert request.level == 3
    assert request.size == "medium"
    assert request.recent_titles == ["Old Story"]
    assert request.language == "en"
    assert request.translation_language == "ru"
    assert request.genre in GENRE_PROMPTS
    story_repo.create.assert_awaited_once_with(
        deck_id=1,
        title="New Story",
        size="medium",
        level=3,
        sentences=[{"text": "Hi.", "translation": "Привет."}],
        target_words=[],
        questions=[],
        language="en",
        translation_language="ru",
        genre=request.genre,
        genre_custom=None,
        preset_id=None,
    )


async def test_generate_uses_selected_genre() -> None:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    story_repo = AsyncMock()
    story_repo.fetch_recent_titles.return_value = []
    story_repo.create.return_value = make_story_mock()
    generator = AsyncMock()
    generator.generate.return_value = GeneratedStory(
        title="New Story",
        sentences=[GeneratedSentence(text="Hi.", translation="Привет.")],
    )
    service = build_service(
        deck_repo=deck_repo,
        card_repo=card_repo,
        story_repo=story_repo,
        generator=generator,
    )

    await service.generate(1, "u1", "medium", 3, "ru", genre="horror")

    request = generator.generate.call_args.args[0]
    assert request.genre == "horror"
    assert request.genre_custom == ""
    assert story_repo.create.call_args.kwargs["genre"] == "horror"
    assert story_repo.create.call_args.kwargs["genre_custom"] is None


async def test_generate_uses_custom_genre() -> None:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    story_repo = AsyncMock()
    story_repo.fetch_recent_titles.return_value = []
    story_repo.create.return_value = make_story_mock()
    generator = AsyncMock()
    generator.generate.return_value = GeneratedStory(
        title="New Story",
        sentences=[GeneratedSentence(text="Hi.", translation="Привет.")],
    )
    service = build_service(
        deck_repo=deck_repo,
        card_repo=card_repo,
        story_repo=story_repo,
        generator=generator,
    )

    await service.generate(1, "u1", "medium", 3, "ru", genre="custom", genre_custom="  pirates  ")

    request = generator.generate.call_args.args[0]
    assert request.genre == "custom"
    assert request.genre_custom == "pirates"
    assert story_repo.create.call_args.kwargs["genre"] == "custom"
    assert story_repo.create.call_args.kwargs["genre_custom"] == "pirates"


async def test_generate_repairs_until_valid() -> None:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    story_repo = AsyncMock()
    story_repo.fetch_recent_titles.return_value = []
    story_repo.create.return_value = make_story_mock()
    settings_repo = AsyncMock()
    settings_repo.get_settings.return_value = StoryGenerationConfig(
        validation_attempts=1,
        temperature=0.9,
        word_quotas={"small": 5, "medium": 10, "large": 15},
        size_specs={"small": (1, 100, 1, 10), "medium": (1, 100, 1, 10), "large": (1, 100, 1, 10)},
    )
    generator = AsyncMock()
    generator.generate.side_effect = [
        GeneratedStory(title="Bad", sentences=[GeneratedSentence(text="The story continues...", translation="...")]),
        GeneratedStory(title="Good", sentences=[GeneratedSentence(text="The story ends.", translation="...")]),
    ]
    service = build_service(
        deck_repo=deck_repo,
        card_repo=card_repo,
        story_repo=story_repo,
        generator=generator,
        generation_settings_repository=settings_repo,
    )

    result = await service.generate(1, "u1", "medium", 3, "ru")

    assert generator.generate.await_count == 2
    assert result["validation"]["passed"] is True
    assert story_repo.create.call_args.kwargs["title"] == "Good"


async def test_generate_applies_settings_temperature_and_quotas() -> None:
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = []
    story_repo = AsyncMock()
    story_repo.fetch_recent_titles.return_value = []
    story_repo.create.return_value = make_story_mock()
    settings_repo = AsyncMock()
    settings_repo.get_settings.return_value = StoryGenerationConfig(
        validation_attempts=0,
        temperature=0.42,
        word_quotas={"small": 1, "medium": 2, "large": 3},
        size_specs={"small": (1, 100, 1, 10), "medium": (1, 100, 1, 10), "large": (1, 100, 1, 10)},
    )
    generator = AsyncMock()
    generator.generate.return_value = GeneratedStory(
        title="New Story",
        sentences=[GeneratedSentence(text="The story ends.", translation="...")],
    )
    service = build_service(
        deck_repo=deck_repo,
        card_repo=card_repo,
        story_repo=story_repo,
        generator=generator,
        generation_settings_repository=settings_repo,
    )

    await service.generate(1, "u1", "medium", 3, "ru")

    request = generator.generate.call_args.args[0]
    assert request.temperature == 0.42
    assert request.size_specs["medium"] == (1, 100, 1, 10)


async def test_list_stories_returns_summaries() -> None:
    story_repo = AsyncMock()
    story = make_story_mock()
    story_repo.fetch_by_deck.return_value = [story]
    service = build_service(story_repo=story_repo)

    summaries = await service.list_stories(5, "u1")

    assert summaries[0]["id"] == "s1"
    assert "sentences" not in summaries[0]
    story_repo.fetch_by_deck.assert_awaited_once_with(5)


async def test_get_story_returns_none_when_missing() -> None:
    story_repo = AsyncMock()
    story_repo.get_by_id_for_user.return_value = None
    service = build_service(story_repo=story_repo)

    assert await service.get_story("missing", "u1") is None


async def test_delete_story_delegates() -> None:
    story_repo = AsyncMock()
    story_repo.delete.return_value = True
    service = build_service(story_repo=story_repo)

    assert await service.delete_story("s1", "u1") is True


async def _create_deck(session: AsyncSession, user_id: str = "u1") -> int:
    result = await session.execute(Deck.__table__.insert().values(name="D", user_id=user_id))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _add_card(
    session: AsyncSession,
    deck_id: int,
    front: str,
    is_draft: bool = False,
) -> None:
    await session.execute(
        Card.__table__.insert().values(
            front=front,
            back="back",
            deck_id=deck_id,
            translations={},
            is_draft=is_draft,
        )
    )
    await session.commit()


async def test_generate_excludes_draft_cards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple")
        await _add_card(session, deck_id, "dog", is_draft=True)

        deck_repo = AsyncMock()
        deck_repo.get_by_id.return_value = Mock(id=deck_id, language="en")
        story_repo = AsyncMock()
        story_repo.fetch_recent_titles.return_value = []
        story_repo.create.return_value = make_story_mock()
        generator = AsyncMock()
        generator.generate.return_value = GeneratedStory(
            title="New Story",
            sentences=[GeneratedSentence(text="apple", translation="яблоко")],
        )
        service = StoryService(
            story_repository=story_repo,
            card_repository=CardRepository(session),
            deck_repository=deck_repo,
            preset_repository=AsyncMock(),
            generator=generator,
            card_service=Mock(),
            translator=AsyncMock(),
        )

        await service.generate(deck_id, "u1", "medium", 3, "ru")

        assert story_repo.create.call_args.kwargs["target_words"] == ["apple"]
