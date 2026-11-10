from unittest.mock import Mock, AsyncMock

import pytest
from ai_language_tutor.services.cards.service import DeckNotFoundError
from ai_language_tutor.services.decks.processing.service import DeckProcessingService
from ai_language_tutor.services.decks.translation.translator import TranslatedWord
from ai_language_tutor.services.decks.difficulty_scoring.scorer import ScoredWord


def make_card(
    card_id: int,
    front: str,
    back: str = "meaning",
    difficulty: int | None = None,
    translations: dict[str, str] | None = None,
) -> Mock:
    card = Mock()
    card.id = card_id
    card.front = front
    card.back = back
    card.difficulty = difficulty
    card.translations = translations or {}
    return card


def build_service(
    cards: list[Mock],
    scorer: AsyncMock | None = None,
    translator: AsyncMock | None = None,
) -> tuple[DeckProcessingService, AsyncMock, AsyncMock, AsyncMock]:
    card_repo = AsyncMock()
    card_repo.fetch_all.return_value = cards
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=1, language="en")
    scorer = scorer or AsyncMock()
    translator = translator or AsyncMock()
    service = DeckProcessingService(card_repo, deck_repo, scorer, translator)
    return service, card_repo, scorer, translator


async def test_raises_when_deck_missing() -> None:
    card_repo = AsyncMock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = None
    service = DeckProcessingService(card_repo, deck_repo, AsyncMock(), AsyncMock())

    with pytest.raises(DeckNotFoundError):
        await service.process_deck(99, "u1", ["score"])


async def test_score_operation_only_touches_unscored_cards() -> None:
    unscored = make_card(1, "alpha")
    scored = make_card(2, "beta", difficulty=5)
    scorer = AsyncMock()
    scorer.score_batch.return_value = [ScoredWord(word="alpha", score=3)]
    service, card_repo, _, translator = build_service([unscored, scored], scorer=scorer)

    result = await service.process_deck(1, "u1", ["score"])

    assert result == {"scored": 1, "translated": 0, "failed": 0, "total": 1, "overwrite_all": False}
    card_repo.update_difficulty.assert_awaited_once_with(1, 3)
    card_repo.update_translation.assert_not_called()
    translator.translate_batch.assert_not_awaited()


async def test_translate_operation_only_touches_untranslated_cards() -> None:
    untranslated = make_card(1, "alpha")
    translated = make_card(2, "beta", translations={"ru": "бета"})
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="alpha", translation="альфа")]
    service, card_repo, scorer, _ = build_service([untranslated, translated], translator=translator)

    result = await service.process_deck(1, "u1", ["translate"])

    assert result == {"scored": 0, "translated": 1, "failed": 0, "total": 1, "overwrite_all": False}
    card_repo.update_translation.assert_awaited_once_with(1, "альфа", "ru")
    card_repo.update_difficulty.assert_not_called()
    scorer.score_batch.assert_not_awaited()


async def test_combined_operations_apply_both() -> None:
    card = make_card(1, "alpha")
    scorer = AsyncMock()
    scorer.score_batch.return_value = [ScoredWord(word="alpha", score=7)]
    translator = AsyncMock()
    translator.translate_batch.return_value = [TranslatedWord(word="alpha", translation="альфа")]
    service, card_repo, _, _ = build_service([card], scorer=scorer, translator=translator)

    result = await service.process_deck(1, "u1", ["score", "translate"])

    assert result == {"scored": 1, "translated": 1, "failed": 0, "total": 1, "overwrite_all": False}
    card_repo.update_difficulty.assert_awaited_once_with(1, 7)
    card_repo.update_translation.assert_awaited_once_with(1, "альфа", "ru")


async def test_overwrite_all_processes_every_card() -> None:
    first = make_card(1, "alpha", difficulty=2, translations={"ru": "альфа"})
    second = make_card(2, "beta", difficulty=8, translations={"ru": "бета"})
    scorer = AsyncMock()
    scorer.score_batch.return_value = [ScoredWord(word="alpha", score=1), ScoredWord(word="beta", score=9)]
    service, card_repo, _, _ = build_service([first, second], scorer=scorer)

    result = await service.process_deck(1, "u1", ["score"], overwrite_all=True, limit=1)

    assert result == {"scored": 2, "translated": 0, "failed": 0, "total": 2, "overwrite_all": True}
    assert card_repo.update_difficulty.call_count == 2


async def test_counts_unparsed_cards_as_failed() -> None:
    first = make_card(1, "alpha")
    second = make_card(2, "beta")
    scorer = AsyncMock()
    scorer.score_batch.return_value = [ScoredWord(word="alpha", score=4)]
    service, card_repo, _, _ = build_service([first, second], scorer=scorer)

    result = await service.process_deck(1, "u1", ["score"])

    assert result == {"scored": 1, "translated": 0, "failed": 1, "total": 2, "overwrite_all": False}
    card_repo.update_difficulty.assert_awaited_once_with(1, 4)


async def test_limit_caps_processed_cards() -> None:
    cards = [make_card(i, f"word{i}") for i in range(1, 6)]
    scorer = AsyncMock()
    scorer.score_batch.return_value = [ScoredWord(word="word1", score=5)]
    service, card_repo, _, _ = build_service(cards, scorer=scorer)

    result = await service.process_deck(1, "u1", ["score"], limit=1)

    assert result["total"] == 1
    assert result["scored"] == 1
    scorer.score_batch.assert_awaited_once()
    assert len(scorer.score_batch.call_args.args[0]) == 1
