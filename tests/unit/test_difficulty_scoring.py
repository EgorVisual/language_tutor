from unittest.mock import Mock, AsyncMock

from ai_language_tutor.services.decks.processing.service import DeckProcessingService
from ai_language_tutor.services.decks.difficulty_scoring.prompt import build_difficulty_prompt
from ai_language_tutor.services.decks.difficulty_scoring.scorer import ScoredWord


def test_difficulty_prompt_uses_learning_and_support_language_names() -> None:
    prompt = build_difficulty_prompt(
        [("ねこ", "cat")],
        learning_language="ja",
        support_language="de",
    )

    assert "German-speaking Japanese learners" in prompt
    assert "For each Japanese word or phrase" in prompt
    assert "for a German-speaking learner" in prompt
    assert "ねこ" in prompt


def test_difficulty_prompt_defaults_to_english_and_russian() -> None:
    prompt = build_difficulty_prompt([("cat", "кошка")])

    assert "Russian-speaking English learners" in prompt


async def test_processing_passes_languages_to_scorer() -> None:
    card = Mock()
    card.id = 1
    card.front = "ねこ"
    card.back = "cat"
    card.difficulty = None
    card.translations = {}

    card_repository = AsyncMock()
    card_repository.fetch_all.return_value = [card]
    deck_repository = AsyncMock()
    deck_repository.get_by_id.return_value = Mock(id=1, language="ja")
    scorer = AsyncMock()
    scorer.score_batch.return_value = [ScoredWord(word="ねこ", score=4)]
    service = DeckProcessingService(
        card_repository=card_repository,
        deck_repository=deck_repository,
        scorer=scorer,
        translator=AsyncMock(),
    )

    result = await service.process_deck(
        1,
        "u1",
        ["score"],
        support_language="de",
    )

    assert result["scored"] == 1
    scorer.score_batch.assert_awaited_once_with(
        [("ねこ", "cat")],
        learning_language="ja",
        support_language="de",
    )
    card_repository.update_difficulty.assert_awaited_once_with(1, 4)
