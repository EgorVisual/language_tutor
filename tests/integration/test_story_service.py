from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from ai_language_tutor.services.stories.service import (
    StoryService,
    StoryNotFoundError,
    StoryGenerationError,
    StoryDeckNotFoundError,
    StoryTranslationUnavailableError,
)
from ai_language_tutor.services.stories.generation.variety import GENRE_PROMPTS
from ai_language_tutor.services.stories.generation.generator import (
    GeneratedStory,
    GeneratedSentence,
)


def build_service(
    deck_repo: Mock | None = None,
    card_repo: Mock | None = None,
    story_repo: Mock | None = None,
    generator: Mock | None = None,
    card_service: Mock | None = None,
    translator: Mock | None = None,
) -> StoryService:
    return StoryService(
        story_repository=story_repo or Mock(),
        card_repository=card_repo or Mock(),
        deck_repository=deck_repo or Mock(),
        generator=generator or Mock(),
        card_service=card_service or Mock(),
        translator=translator or Mock(),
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
    story.target_words = []
    story.created_at = datetime(2025, 1, 1, tzinfo=timezone.utc)
    return story


def test_generate_raises_when_deck_missing() -> None:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = None
    service = build_service(deck_repo=deck_repo)

    with pytest.raises(StoryDeckNotFoundError):
        service.generate(99, "u1", "medium", 3, "ru")


def test_generate_raises_when_generator_returns_none() -> None:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = Mock()
    card_repo.fetch_all.return_value = []
    generator = Mock()
    generator.generate.return_value = None
    service = build_service(deck_repo=deck_repo, card_repo=card_repo, generator=generator)

    with pytest.raises(StoryGenerationError):
        service.generate(1, "u1", "medium", 3, "ru")


def test_generate_builds_request_and_saves_story() -> None:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = Mock()
    card_repo.fetch_all.return_value = []
    story_repo = Mock()
    story_repo.fetch_recent_titles.return_value = ["Old Story"]
    story_repo.create.return_value = make_story_mock()
    generator = Mock()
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

    result = service.generate(1, "u1", "medium", 3, "ru")

    assert result["id"] == "s1"
    request = generator.generate.call_args.args[0]
    assert request.level == 3
    assert request.size == "medium"
    assert request.recent_titles == ["Old Story"]
    assert request.language == "en"
    assert request.translation_language == "ru"
    assert request.genre in GENRE_PROMPTS
    story_repo.create.assert_called_once_with(
        deck_id=1,
        title="New Story",
        size="medium",
        level=3,
        sentences=[{"text": "Hi.", "translation": "Привет."}],
        target_words=[],
        language="en",
        translation_language="ru",
        genre=request.genre,
        genre_custom=None,
    )


def test_generate_uses_selected_genre() -> None:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = Mock()
    card_repo.fetch_all.return_value = []
    story_repo = Mock()
    story_repo.fetch_recent_titles.return_value = []
    story_repo.create.return_value = make_story_mock()
    generator = Mock()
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

    service.generate(1, "u1", "medium", 3, "ru", genre="horror")

    request = generator.generate.call_args.args[0]
    assert request.genre == "horror"
    assert request.genre_custom == ""
    assert story_repo.create.call_args.kwargs["genre"] == "horror"
    assert story_repo.create.call_args.kwargs["genre_custom"] is None


def test_generate_uses_custom_genre() -> None:
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    card_repo = Mock()
    card_repo.fetch_all.return_value = []
    story_repo = Mock()
    story_repo.fetch_recent_titles.return_value = []
    story_repo.create.return_value = make_story_mock()
    generator = Mock()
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

    service.generate(1, "u1", "medium", 3, "ru", genre="custom", genre_custom="  pirates  ")

    request = generator.generate.call_args.args[0]
    assert request.genre == "custom"
    assert request.genre_custom == "pirates"
    assert story_repo.create.call_args.kwargs["genre"] == "custom"
    assert story_repo.create.call_args.kwargs["genre_custom"] == "pirates"


def test_list_stories_returns_summaries() -> None:
    story_repo = Mock()
    story = make_story_mock()
    story_repo.fetch_by_deck.return_value = [story]
    service = build_service(story_repo=story_repo)

    summaries = service.list_stories(5, "u1")

    assert summaries[0]["id"] == "s1"
    assert "sentences" not in summaries[0]
    story_repo.fetch_by_deck.assert_called_once_with(5)


def test_get_story_returns_none_when_missing() -> None:
    story_repo = Mock()
    story_repo.get_by_id_for_user.return_value = None
    service = build_service(story_repo=story_repo)

    assert service.get_story("missing", "u1") is None


def test_delete_story_delegates() -> None:
    story_repo = Mock()
    story_repo.delete.return_value = True
    service = build_service(story_repo=story_repo)

    assert service.delete_story("s1", "u1") is True


def test_save_card_translates_and_creates_card() -> None:
    story_repo = Mock()
    story_repo.get_by_id_for_user.return_value = make_story_mock()
    translator = Mock()
    translated = Mock()
    translated.translation = "банк"
    translator.translate_batch.return_value = [translated]
    card_service = Mock()
    card_service.create_card.return_value = {"id": 9}
    service = build_service(
        story_repo=story_repo,
        translator=translator,
        card_service=card_service,
    )

    result = service.save_card("s1", "u1", "bank", "I go to the bank.", "ru")

    assert result == {"id": 9}
    translator.translate_batch.assert_called_once_with(
        [("bank", "I go to the bank.")],
        source_language="en",
        target_language="ru",
    )
    card_service.create_card.assert_called_once_with(
        front="bank",
        back="банк",
        deck_id=5,
        example="I go to the bank.",
        translation="банк",
        support_language="ru",
        user_id="u1",
    )


def test_save_card_raises_when_story_missing() -> None:
    story_repo = Mock()
    story_repo.get_by_id_for_user.return_value = None
    service = build_service(story_repo=story_repo)

    with pytest.raises(StoryNotFoundError):
        service.save_card("missing", "u1", "bank", None, "ru")


def test_save_card_raises_when_translation_fails() -> None:
    story_repo = Mock()
    story_repo.get_by_id_for_user.return_value = make_story_mock()
    translator = Mock()
    translator.translate_batch.return_value = []
    service = build_service(story_repo=story_repo, translator=translator)

    with pytest.raises(StoryTranslationUnavailableError):
        service.save_card("s1", "u1", "bank", None, "ru")
