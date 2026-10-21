from unittest.mock import Mock

from ai_language_tutor.services.cards.service import CardService


RAW_RESPONSE = """Nice to meet you!

---

**Correction:** It is nice to meet you.
**Why:** Fixed the word order.
**Upgrade:** Pleased to meet you.

**New words:**
**apple** — яблоко
**to run** — бежать
"""


def build_service(repository: Mock, deck_repository: Mock) -> CardService:
    return CardService(
        repository=repository,
        deck_repository=deck_repository,
        translator=Mock(),
        scheduler=Mock(),
    )


def test_collect_uses_explicit_deck_when_available() -> None:
    repository = Mock()
    repository.get_by_front.return_value = None
    deck = Mock(id=5)
    deck_repository = Mock()
    deck_repository.get_by_id.return_value = deck
    service = build_service(repository, deck_repository)

    added = service.collect_from_exchange(
        RAW_RESPONSE, "u1", deck_id=5, language="en", support_language="ru"
    )

    assert added == 2
    deck_repository.get_or_create_default_for_language.assert_not_called()
    assert repository.create.call_args_list[0].kwargs["deck_id"] == 5
    assert repository.create.call_args_list[0].kwargs["translations"] == {"ru": "яблоко"}


def test_collect_falls_back_to_default_deck_for_language() -> None:
    repository = Mock()
    repository.get_by_front.return_value = None
    default_deck = Mock(id=11)
    deck_repository = Mock()
    deck_repository.get_or_create_default_for_language.return_value = default_deck
    service = build_service(repository, deck_repository)

    added = service.collect_from_exchange(RAW_RESPONSE, "u1", language="ja", support_language="de")

    assert added == 2
    deck_repository.get_or_create_default_for_language.assert_called_once_with("u1", "ja")
    assert repository.create.call_args_list[0].kwargs["deck_id"] == 11
    assert repository.create.call_args_list[0].kwargs["translations"] == {"de": "яблоко"}


def test_collect_skips_existing_words() -> None:
    repository = Mock()
    repository.get_by_front.return_value = Mock(id=1)
    deck_repository = Mock()
    deck_repository.get_or_create_default_for_language.return_value = Mock(id=11)
    service = build_service(repository, deck_repository)

    added = service.collect_from_exchange(RAW_RESPONSE, "u1", language="en")

    assert added == 0
    repository.create.assert_not_called()
