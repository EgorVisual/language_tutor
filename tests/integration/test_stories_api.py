from typing import Any
import asyncio
from unittest.mock import Mock
from collections.abc import Coroutine

import pytest
from fastapi import HTTPException
from pydantic import ValidationError
from ai_language_tutor.services.cards.service import CardAlreadyExistsError
from ai_language_tutor.services.stories.service import (
    StoryNotFoundError,
    StoryGenerationError,
    StoryDeckNotFoundError,
    StoryTranslationUnavailableError,
)
from ai_language_tutor.services.decks.translation.translator import TranslatedWord

from api.v1.routes.stories import (
    get_story,
    delete_story,
    list_stories,
    generate_story,
    translate_text,
    save_card_from_story,
)
from api.v1.scheme.stories import SaveCardRequest, TranslateRequest, GenerateStoryRequest


def _run(coro: Coroutine[Any, Any, Any]) -> Any:
    return asyncio.run(coro)


def make_user() -> Mock:
    return Mock(id="u1", support_language="ru")


def test_generate_story_returns_story() -> None:
    service = Mock()
    service.generate.return_value = {"id": "s1", "title": "Story"}
    body = GenerateStoryRequest(deck_id=1, size="medium", level=3)

    assert _run(generate_story(body, make_user(), service)) == {"id": "s1", "title": "Story"}
    service.generate.assert_called_once_with(1, "u1", "medium", 3, "ru", None, None)


def test_generate_story_passes_preset_genre() -> None:
    service = Mock()
    service.generate.return_value = {"id": "s1", "title": "Story"}
    body = GenerateStoryRequest(deck_id=1, genre="fantasy")

    _run(generate_story(body, make_user(), service))

    service.generate.assert_called_once_with(1, "u1", "medium", 3, "ru", "fantasy", None)


def test_generate_story_passes_custom_genre() -> None:
    service = Mock()
    service.generate.return_value = {"id": "s1", "title": "Story"}
    body = GenerateStoryRequest(deck_id=1, genre="custom", genre_custom="  pirates  ")

    _run(generate_story(body, make_user(), service))

    assert body.genre_custom == "pirates"
    service.generate.assert_called_once_with(1, "u1", "medium", 3, "ru", "custom", "pirates")


def test_generate_story_rejects_unknown_genre() -> None:
    with pytest.raises(ValidationError):
        GenerateStoryRequest(deck_id=1, genre="space_opera")


def test_generate_story_requires_custom_genre_text() -> None:
    with pytest.raises(ValidationError):
        GenerateStoryRequest(deck_id=1, genre="custom")
    with pytest.raises(ValidationError):
        GenerateStoryRequest(deck_id=1, genre="custom", genre_custom="   ")


def test_generate_story_rejects_too_long_custom_genre() -> None:
    with pytest.raises(ValidationError):
        GenerateStoryRequest(deck_id=1, genre="custom", genre_custom="x" * 121)


def test_generate_story_ignores_custom_text_without_custom_genre() -> None:
    body = GenerateStoryRequest(deck_id=1, genre="drama", genre_custom="ignored")

    assert body.genre_custom is None


def test_generate_story_deck_not_found_returns_404() -> None:
    service = Mock()
    service.generate.side_effect = StoryDeckNotFoundError(1)

    with pytest.raises(HTTPException) as exc:
        _run(generate_story(GenerateStoryRequest(deck_id=99), make_user(), service))
    assert exc.value.status_code == 404


def test_generate_story_generation_failure_returns_502() -> None:
    service = Mock()
    service.generate.side_effect = StoryGenerationError(1)

    with pytest.raises(HTTPException) as exc:
        _run(generate_story(GenerateStoryRequest(deck_id=1), make_user(), service))
    assert exc.value.status_code == 502


def test_generate_story_defaults_to_medium_level_three() -> None:
    body = GenerateStoryRequest(deck_id=1)

    assert body.size == "medium"
    assert body.level == 3


def test_generate_story_rejects_invalid_params() -> None:
    with pytest.raises(ValidationError):
        GenerateStoryRequest(deck_id=1, size="huge")
    with pytest.raises(ValidationError):
        GenerateStoryRequest(deck_id=1, level=7)


def test_list_stories_returns_summaries() -> None:
    service = Mock()
    service.list_stories.return_value = [{"id": "s1"}]

    assert _run(list_stories(deck_id=7, current_user=make_user(), story_service=service)) == [{"id": "s1"}]
    service.list_stories.assert_called_once_with(7, "u1")


def test_get_story_missing_returns_404() -> None:
    service = Mock()
    service.get_story.return_value = None

    with pytest.raises(HTTPException) as exc:
        _run(get_story("missing", make_user(), service))
    assert exc.value.status_code == 404


def test_get_story_returns_full_story() -> None:
    service = Mock()
    service.get_story.return_value = {"id": "s1", "sentences": []}

    assert _run(get_story("s1", make_user(), service)) == {"id": "s1", "sentences": []}


def test_delete_story_missing_returns_404() -> None:
    service = Mock()
    service.delete_story.return_value = False

    with pytest.raises(HTTPException) as exc:
        _run(delete_story("missing", make_user(), service))
    assert exc.value.status_code == 404


def test_delete_story_returns_ok() -> None:
    service = Mock()
    service.delete_story.return_value = True

    assert _run(delete_story("s1", make_user(), service)) == {"ok": True}


def test_save_card_missing_story_returns_404() -> None:
    service = Mock()
    service.save_card.side_effect = StoryNotFoundError("s1")

    with pytest.raises(HTTPException) as exc:
        _run(save_card_from_story("s1", SaveCardRequest(front="word"), make_user(), service))
    assert exc.value.status_code == 404


def test_save_card_duplicate_returns_409() -> None:
    service = Mock()
    service.save_card.side_effect = CardAlreadyExistsError("word")

    with pytest.raises(HTTPException) as exc:
        _run(save_card_from_story("s1", SaveCardRequest(front="word"), make_user(), service))
    assert exc.value.status_code == 409


def test_save_card_translation_failure_returns_502() -> None:
    service = Mock()
    service.save_card.side_effect = StoryTranslationUnavailableError("s1")

    with pytest.raises(HTTPException) as exc:
        _run(save_card_from_story("s1", SaveCardRequest(front="word"), make_user(), service))
    assert exc.value.status_code == 502


def test_save_card_success() -> None:
    service = Mock()
    service.save_card.return_value = {"id": 42}

    request = SaveCardRequest(front="word", sentence="A sentence.")
    result = _run(save_card_from_story("s1", request, make_user(), service))

    assert result == {"id": 42}
    service.save_card.assert_called_once_with("s1", "u1", "word", "A sentence.", "ru")


def test_translate_text_returns_translation() -> None:
    translator = Mock()
    translator.translate_batch.return_value = [TranslatedWord(word="bank", translation="банк")]

    response = _run(translate_text(TranslateRequest(text="bank"), make_user(), translator))

    assert response.translation == "банк"
    translator.translate_batch.assert_called_once_with(
        [("bank", "")], source_language="en", target_language="ru"
    )


def test_translate_text_failure_returns_502() -> None:
    translator = Mock()
    translator.translate_batch.return_value = []

    with pytest.raises(HTTPException) as exc:
        _run(translate_text(TranslateRequest(text="bank"), make_user(), translator))
    assert exc.value.status_code == 502
