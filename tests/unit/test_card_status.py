from datetime import datetime, timezone, timedelta

from ai_language_tutor.domain.models.card import Card
from ai_language_tutor.services.cards.utils.card_status import CardStatus, card_status


NOW = datetime(2026, 1, 15, 12, 0, tzinfo=timezone.utc)


def _card(repetitions: int, interval_minutes: int, due_at: datetime) -> Card:
    card = Card(front="front", back="back")
    card.repetitions = repetitions
    card.interval_minutes = interval_minutes
    card.due_at = due_at
    return card


def test_new_card_is_new() -> None:
    card = _card(0, 0, NOW)
    assert card_status(card, NOW) is CardStatus.NEW


def test_new_card_with_future_due_is_still_new() -> None:
    card = _card(0, 0, NOW + timedelta(days=1))
    assert card_status(card, NOW) is CardStatus.NEW


def test_interval_only_due_is_learning() -> None:
    card = _card(0, 1440, NOW - timedelta(minutes=5))
    assert card_status(card, NOW) is CardStatus.LEARNING


def test_interval_only_future_due_is_waiting() -> None:
    card = _card(0, 1440, NOW + timedelta(minutes=5))
    assert card_status(card, NOW) is CardStatus.WAITING


def test_review_due_is_learning() -> None:
    card = _card(3, 8640, NOW - timedelta(days=40))
    assert card_status(card, NOW) is CardStatus.LEARNING


def test_review_future_due_is_waiting() -> None:
    card = _card(3, 8640, NOW + timedelta(days=6))
    assert card_status(card, NOW) is CardStatus.WAITING


def test_due_at_equal_now_is_learning() -> None:
    card = _card(1, 1440, NOW)
    assert card_status(card, NOW) is CardStatus.LEARNING
