from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

import pytest
from ai_language_tutor.services.cards.service import (
    CardService,
    TranslationUnavailableError,
)
from ai_language_tutor.services.decks.translation.translator import TranslatedWord


def build_service(repo: AsyncMock, translator: AsyncMock) -> CardService:
    return CardService(repository=repo, deck_repository=AsyncMock(), translator=translator)


def make_card(translations: dict[str, str] | None) -> Mock:
    card = Mock()
    card.id = 1
    card.front = "hello"
    card.back = "приветствие"
    card.translations = translations or {}
    card.example = None
    card.transcription = None
    card.difficulty = None
    card.part_of_speech = None
    card.deck_id = 1
    card.ease_factor = 2.5
    card.interval_minutes = 0
    card.repetitions = 0
    card.review_count = 0
    card.lapses = 0
    card.due_at = datetime.now(timezone.utc)
    card.created_at = datetime.now(timezone.utc)
    return card


async def test_translate_card_returns_cached_translation_without_llm() -> None:
    card = make_card({"ru": "привет"})
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    translator = AsyncMock()
    service = build_service(repo, translator)

    result = await service.translate_card(1, "u1")

    assert result is not None
    assert result["translation"] == "привет"
    assert result["translations"] == {"ru": "привет"}
    translator.translate_batch.assert_not_awaited()
    repo.save.assert_not_called()


async def test_translate_card_fetches_and_saves() -> None:
    card = make_card(None)
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    deck = Mock()
    deck.language = "en"
    repo_decks = AsyncMock()
    repo_decks.get_by_id.return_value = deck
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="hello", translation="привет")]
    service = CardService(repository=repo, deck_repository=repo_decks, translator=translator)

    result = await service.translate_card(1, "u1")

    assert result is not None
    assert result["translation"] == "привет"
    translator.translate_batch.assert_awaited_once_with(
        [("hello", "приветствие")],
        source_language="en",
        target_language="ru",
    )
    repo.save.assert_awaited_once_with(card)


async def test_translate_card_missing_returns_none() -> None:
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = None
    translator = AsyncMock()
    service = build_service(repo, translator)

    assert await service.translate_card(999, "u1") is None
    translator.translate_batch.assert_not_awaited()


async def test_translate_card_llm_failure_raises_and_keeps_field() -> None:
    card = make_card(None)
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    translator = AsyncMock()
    translator.translate_batch.return_value = []
    service = build_service(repo, translator)

    with pytest.raises(TranslationUnavailableError):
        await service.translate_card(1, "u1")

    assert card.translations == {}
    repo.save.assert_not_called()
