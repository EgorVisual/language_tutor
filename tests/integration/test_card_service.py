from datetime import datetime, timezone
from unittest.mock import Mock

import pytest
from ai_language_tutor.services.cards.service import CardService, DeckNotFoundError, CardAlreadyExistsError
from ai_language_tutor.services.cards.utils.scheduler import Grade


def build_service(
    repo: Mock,
    deck_repo: Mock | None = None,
    daily_goal_service: Mock | None = None,
) -> CardService:
    if daily_goal_service is None:
        daily_goal_service = Mock()
        daily_goal_service.record_review.return_value = None
    return CardService(
        repository=repo,
        deck_repository=deck_repo or Mock(),
        daily_goal_service=daily_goal_service,
    )


def test_collect_from_exchange_creates_card_for_new_word() -> None:
    repo = Mock()
    repo.get_by_front.return_value = None
    deck_repo = Mock()
    deck_repo.get_or_create_default_for_language.return_value = Mock(id=5)
    service = build_service(repo, deck_repo)

    raw = (
        "Hello! Nice to meet you.\n---\n"
        "**Upgrade:** Try **accommodate** — to provide with a room.\n"
        "**Why:** because.\n"
    )

    added = service.collect_from_exchange(raw, "u1")

    assert added == 1
    deck_repo.get_or_create_default_for_language.assert_called_once_with("u1", "en")
    repo.get_by_front.assert_called_once_with("accommodate", 5, "u1")
    repo.create.assert_called_once_with(
        front="accommodate",
        back="to provide with a room.",
        deck_id=5,
        translations={"ru": "to provide with a room."},
    )


def test_collect_from_exchange_skips_duplicates_and_headers() -> None:
    repo = Mock()
    repo.get_by_front.side_effect = [Mock(), None]
    deck_repo = Mock()
    deck_repo.get_or_create_default_for_language.return_value = Mock(id=5)
    service = build_service(repo, deck_repo)

    raw = "**hello** — greeting.\n---\n**world** — the earth.\n"

    added = service.collect_from_exchange(raw, "u1")

    assert added == 1
    assert repo.create.call_count == 1
    repo.create.assert_called_once_with(
        front="world", back="the earth.", deck_id=5, translations={"ru": "the earth."}
    )


def test_collect_from_exchange_returns_zero_for_empty_text() -> None:
    repo = Mock()
    repo.get_by_front.return_value = None
    service = build_service(repo)

    assert service.collect_from_exchange("Just a casual chat.\n", "u1") == 0
    repo.create.assert_not_called()


def test_create_card_raises_on_duplicate_front_in_deck() -> None:
    repo = Mock()
    repo.get_by_front.return_value = Mock()
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = Mock(id=3)
    service = build_service(repo, deck_repo)

    with pytest.raises(CardAlreadyExistsError):
        service.create_card("hello", "привет", deck_id=3, user_id="u1")
    repo.create.assert_not_called()


def test_create_card_raises_when_deck_missing() -> None:
    repo = Mock()
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = None
    service = build_service(repo, deck_repo)

    with pytest.raises(DeckNotFoundError):
        service.create_card("hello", "привет", deck_id=99, user_id="u1")


def _card_mock(card_id: int = 7, deck_id: int = 1) -> Mock:
    card = Mock()
    card.id = card_id
    card.deck_id = deck_id
    card.translations = {}
    card.repetitions = 0
    card.interval_minutes = 0
    card.ease_factor = 2.5
    card.review_count = 0
    card.lapses = 0
    card.due_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    card.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return card


def test_update_card_updates_fields_and_saves() -> None:
    card = _card_mock()
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    repo.get_by_front.return_value = None
    service = build_service(repo)

    result = service.update_card(7, "planet", "планета", "u1", example="The Earth is a planet.")

    assert result is not None
    assert card.front == "planet"
    assert card.back == "планета"
    assert card.example == "The Earth is a planet."
    repo.save.assert_called_once_with(card)


def test_update_card_allows_keeping_own_front() -> None:
    card = _card_mock()
    existing = Mock()
    existing.id = 7
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    repo.get_by_front.return_value = existing
    service = build_service(repo)

    result = service.update_card(7, "planet", "планета", "u1")

    assert result is not None
    assert card.front == "planet"


def test_update_card_raises_on_duplicate_front_of_other_card() -> None:
    card = Mock()
    card.id = 7
    card.deck_id = 1
    card.translations = {}
    other = Mock()
    other.id = 9
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    repo.get_by_front.return_value = other
    service = build_service(repo)

    with pytest.raises(CardAlreadyExistsError):
        service.update_card(7, "planet", "планета", "u1")


def test_update_card_missing_returns_none() -> None:
    repo = Mock()
    repo.get_by_id_for_user.return_value = None
    service = build_service(repo)

    assert service.update_card(999, "planet", "планета", "u1") is None
    repo.save.assert_not_called()


def test_review_card_applies_schedule_and_saves() -> None:
    card = Mock()
    card.id = 1
    card.repetitions = 0
    card.ease_factor = 2.5
    card.interval_minutes = 0
    card.review_count = 0
    card.lapses = 0
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    service = build_service(repo)

    result = service.review_card(1, "u1", Grade.GOOD)

    assert result is not None
    assert result["interval_minutes"] == 1440
    assert result["grade"] == "good"
    assert card.repetitions == 1
    assert card.interval_minutes == 1440
    assert card.review_count == 1
    assert card.lapses == 0
    repo.save.assert_called_once_with(card)


def test_review_card_again_increments_lapses() -> None:
    card = Mock()
    card.id = 1
    card.repetitions = 2
    card.ease_factor = 2.5
    card.interval_minutes = 1440
    card.review_count = 3
    card.lapses = 1
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    service = build_service(repo)

    result = service.review_card(1, "u1", Grade.AGAIN)

    assert result is not None
    assert card.review_count == 4
    assert card.lapses == 2
    repo.save.assert_called_once_with(card)


def test_review_card_missing_returns_none() -> None:
    repo = Mock()
    repo.get_by_id_for_user.return_value = None
    service = build_service(repo)

    assert service.review_card(999, "u1", Grade.GOOD) is None
    repo.save.assert_not_called()


def test_review_card_response_uses_interval_minutes_for_format_duration() -> None:
    card = Mock()
    card.id = 42
    card.repetitions = 3
    card.ease_factor = 2.5
    card.interval_minutes = 8640
    card.review_count = 0
    card.lapses = 0
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    service = build_service(repo)

    result = service.review_card(42, "u1", Grade.GOOD)

    assert result is not None
    assert "interval_minutes" in result
    assert "interval_days" not in result
    assert isinstance(result["interval_minutes"], int)
    assert result["grade"] == "good"
    assert "due_at" in result


def test_delete_card_delegates_to_repository() -> None:
    repo = Mock()
    repo.delete.return_value = True
    service = build_service(repo)

    assert service.delete_card(42, "u1") is True
    repo.delete.assert_called_once_with(42)


def _review_card_with_deck(deck_id: int | None) -> Mock:
    card = Mock()
    card.id = 1
    card.deck_id = deck_id
    card.repetitions = 0
    card.ease_factor = 2.5
    card.interval_minutes = 0
    card.review_count = 0
    card.lapses = 0
    return card


def test_review_card_records_daily_goal_on_success() -> None:
    card = _review_card_with_deck(deck_id=5)
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    progress = {"deck_id": 5, "daily_goal": 20, "reviewed": 1, "reached": False, "msk_date": "2026-01-01"}
    daily_goal_service = Mock()
    daily_goal_service.record_review.return_value = progress
    service = build_service(repo, daily_goal_service=daily_goal_service)

    result = service.review_card(1, "u1", Grade.GOOD)

    daily_goal_service.record_review.assert_called_once_with(1, 5, "u1")
    assert result is not None
    assert result["daily_goal"] == progress


def test_review_card_again_does_not_record_daily_goal() -> None:
    card = _review_card_with_deck(deck_id=5)
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    daily_goal_service = Mock()
    service = build_service(repo, daily_goal_service=daily_goal_service)

    result = service.review_card(1, "u1", Grade.AGAIN)

    daily_goal_service.record_review.assert_not_called()
    assert result is not None
    assert result["daily_goal"] is None


def test_review_card_without_deck_does_not_record_daily_goal() -> None:
    card = _review_card_with_deck(deck_id=None)
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    daily_goal_service = Mock()
    service = build_service(repo, daily_goal_service=daily_goal_service)

    result = service.review_card(1, "u1", Grade.EASY)

    daily_goal_service.record_review.assert_not_called()
    assert result is not None
    assert result["daily_goal"] is None


def test_review_card_keeps_sm2_fields_and_counters() -> None:
    card = _review_card_with_deck(deck_id=5)
    repo = Mock()
    repo.get_by_id_for_user.return_value = card
    daily_goal_service = Mock()
    daily_goal_service.record_review.return_value = None
    service = build_service(repo, daily_goal_service=daily_goal_service)

    result = service.review_card(1, "u1", Grade.GOOD)

    assert result is not None
    assert card.repetitions == 1
    assert card.interval_minutes == 1440
    assert card.review_count == 1
    assert card.lapses == 0
    assert card.ease_factor == pytest.approx(2.45)
    repo.save.assert_called_once_with(card)
