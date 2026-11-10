from unittest.mock import Mock, AsyncMock

from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.cards.mappers.card_mapper import card_to_dict


def make_card(translations: dict[str, str] | None = None) -> Mock:
    card = Mock()
    card.id = 1
    card.front = "hello"
    card.back = "back"
    card.translations = translations if translations is not None else {}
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
    card.due_at = Mock(isoformat=Mock(return_value="2026-01-01T00:00:00+00:00"))
    card.created_at = Mock(isoformat=Mock(return_value="2026-01-01T00:00:00+00:00"))
    return card


def test_card_to_dict_returns_full_translations_and_selected_translation() -> None:
    card = make_card({"ru": "привет", "de": "hallo"})

    result = card_to_dict(card, "de")

    assert result["translations"] == {"ru": "привет", "de": "hallo"}
    assert result["translation"] == "hallo"


def test_card_to_dict_without_support_language_has_no_flat_translation() -> None:
    card = make_card({"ru": "привет"})

    result = card_to_dict(card)

    assert result["translation"] is None
    assert result["translations"] == {"ru": "привет"}


def test_card_to_dict_computes_again_percent() -> None:
    card = make_card()
    card.review_count = 5
    card.lapses = 2

    result = card_to_dict(card)

    assert result["again_percent"] == 40


def test_card_to_dict_again_percent_null_without_reviews() -> None:
    card = make_card()

    result = card_to_dict(card)

    assert result["again_percent"] is None


async def test_update_card_preserves_other_language_translations() -> None:
    card = make_card({"ru": "привет", "de": "hallo"})
    repository = AsyncMock()
    repository.get_by_id_for_user.return_value = card
    repository.get_by_front.return_value = None
    service = CardService(repository=repository, translator=Mock(), scheduler=Mock())

    result = await service.update_card(1, "hello", "hi", "u1", translation="привет!", support_language="ru")

    assert result is not None
    assert result["translations"] == {"ru": "привет!", "de": "hallo"}
    assert card.translations == {"ru": "привет!", "de": "hallo"}
    repository.save.assert_awaited_once_with(card)


async def test_update_card_with_empty_translation_removes_only_support_language() -> None:
    card = make_card({"ru": "привет", "de": "hallo"})
    repository = AsyncMock()
    repository.get_by_id_for_user.return_value = card
    repository.get_by_front.return_value = None
    service = CardService(repository=repository, translator=Mock(), scheduler=Mock())

    result = await service.update_card(1, "hello", "hi", "u1", translation=None, support_language="ru")

    assert result is not None
    assert result["translations"] == {"de": "hallo"}
