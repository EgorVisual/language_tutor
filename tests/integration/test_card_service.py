from datetime import datetime, timezone
from unittest.mock import Mock, AsyncMock

import pytest
from ai_language_tutor.services.cards.service import CardService, DeckNotFoundError, CardAlreadyExistsError
from ai_language_tutor.services.cards.utils.scheduler import Grade


def build_service(
    repo: AsyncMock,
    deck_repo: AsyncMock | None = None,
    gamification_service: AsyncMock | None = None,
) -> CardService:
    if gamification_service is None:
        gamification_service = AsyncMock()
        gamification_service.award_card_review.return_value = 1
    return CardService(
        repository=repo,
        deck_repository=deck_repo or AsyncMock(),
        gamification_service=gamification_service,
        activity_log_service=AsyncMock(),
    )


async def test_collect_from_exchange_creates_card_for_new_word() -> None:
    repo = AsyncMock()
    repo.get_by_front.return_value = None
    deck_repo = AsyncMock()
    deck_repo.get_or_create_default_for_language.return_value = Mock(id=5)
    service = build_service(repo, deck_repo)

    raw = (
        "Hello! Nice to meet you.\n---\n**Upgrade:** Try **accommodate** — to provide with a room.\n**Why:** because.\n"
    )

    added = await service.collect_from_exchange(raw, "u1")

    assert added == 1
    deck_repo.get_or_create_default_for_language.assert_awaited_once_with("u1", "en")
    repo.get_by_front.assert_awaited_once_with("accommodate", 5, "u1")
    repo.create.assert_awaited_once_with(
        front="accommodate",
        back="to provide with a room.",
        deck_id=5,
        translations={"ru": "to provide with a room."},
        is_draft=True,
    )


async def test_collect_from_exchange_skips_duplicates_and_headers() -> None:
    repo = AsyncMock()
    repo.get_by_front.side_effect = [Mock(), None]
    deck_repo = AsyncMock()
    deck_repo.get_or_create_default_for_language.return_value = Mock(id=5)
    service = build_service(repo, deck_repo)

    raw = "**hello** — greeting.\n---\n**world** — the earth.\n"

    added = await service.collect_from_exchange(raw, "u1")

    assert added == 1
    assert repo.create.call_count == 1
    repo.create.assert_awaited_once_with(
        front="world", back="the earth.", deck_id=5, translations={"ru": "the earth."}, is_draft=True
    )


async def test_collect_from_exchange_returns_zero_for_empty_text() -> None:
    repo = AsyncMock()
    repo.get_by_front.return_value = None
    service = build_service(repo)

    assert await service.collect_from_exchange("Just a casual chat.\n", "u1") == 0
    repo.create.assert_not_called()


async def test_create_card_raises_on_duplicate_front_and_back_in_deck() -> None:
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = Mock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=3)
    service = build_service(repo, deck_repo)

    with pytest.raises(CardAlreadyExistsError):
        await service.create_card("hello", "привет", deck_id=3, user_id="u1")
    repo.create.assert_not_called()


async def test_create_card_allows_same_front_with_different_back() -> None:
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = None
    repo.create.return_value = _card_mock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=3)
    service = build_service(repo, deck_repo)

    result = await service.create_card("hello", "привет", deck_id=3, user_id="u1")

    assert result is not None
    repo.get_by_front_and_back.assert_awaited_once_with("hello", 3, "привет", "u1")
    repo.create.assert_awaited_once()


async def test_create_card_raises_when_deck_missing() -> None:
    repo = AsyncMock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = None
    service = build_service(repo, deck_repo)

    with pytest.raises(DeckNotFoundError):
        await service.create_card("hello", "привет", deck_id=99, user_id="u1")


async def test_create_card_as_draft_passes_flag() -> None:
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = None
    repo.create.return_value = _card_mock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=3)
    service = build_service(repo, deck_repo)

    result = await service.create_card("hello", "привет", deck_id=3, user_id="u1", support_language="ru", is_draft=True)

    assert result is not None
    repo.create.assert_awaited_once_with(
        front="hello",
        back="привет",
        deck_id=3,
        example=None,
        transcription=None,
        part_of_speech=None,
        translations={},
        is_draft=True,
    )


async def test_create_card_as_draft_without_back() -> None:
    repo = AsyncMock()
    repo.get_by_front_and_back.return_value = None
    repo.create.return_value = _card_mock()
    deck_repo = AsyncMock()
    deck_repo.get_by_id.return_value = Mock(id=3)
    service = build_service(repo, deck_repo)

    result = await service.create_card("hello", "", deck_id=3, user_id="u1", is_draft=True)

    assert result is not None
    repo.create.assert_awaited_once_with(
        front="hello",
        back=None,
        deck_id=3,
        example=None,
        transcription=None,
        part_of_speech=None,
        translations={},
        is_draft=True,
    )


async def test_promote_card_sets_draft_false_and_returns_payload() -> None:
    card = _card_mock()
    card.is_draft = True
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    service = build_service(repo)

    result = await service.promote_card(7, "u1", support_language="ru")

    assert result is not None
    assert card.is_draft is False
    repo.save.assert_awaited_once_with(card)


async def test_promote_card_missing_returns_none() -> None:
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = None
    service = build_service(repo)

    assert await service.promote_card(999, "u1") is None
    repo.save.assert_not_called()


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
    card.is_draft = False
    card.due_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    card.created_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
    return card


async def test_update_card_updates_fields_and_saves() -> None:
    card = _card_mock()
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    repo.get_by_front_and_back.return_value = None
    service = build_service(repo)

    result = await service.update_card(7, "planet", "планета", "u1", example="The Earth is a planet.")

    assert result is not None
    assert card.front == "planet"
    assert card.back == "планета"
    assert card.example == "The Earth is a planet."
    repo.save.assert_awaited_once_with(card)


async def test_update_card_allows_keeping_own_front_and_back() -> None:
    card = _card_mock()
    existing = Mock()
    existing.id = 7
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    repo.get_by_front_and_back.return_value = existing
    service = build_service(repo)

    result = await service.update_card(7, "planet", "планета", "u1")

    assert result is not None
    assert card.front == "planet"


async def test_update_card_raises_on_duplicate_front_and_back_of_other_card() -> None:
    card = Mock()
    card.id = 7
    card.deck_id = 1
    card.translations = {}
    other = Mock()
    other.id = 9
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    repo.get_by_front_and_back.return_value = other
    service = build_service(repo)

    with pytest.raises(CardAlreadyExistsError):
        await service.update_card(7, "planet", "планета", "u1")


async def test_update_card_missing_returns_none() -> None:
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = None
    service = build_service(repo)

    assert await service.update_card(999, "planet", "планета", "u1") is None
    repo.save.assert_not_called()


async def test_review_card_applies_schedule_and_saves() -> None:
    card = Mock()
    card.id = 1
    card.repetitions = 0
    card.ease_factor = 2.5
    card.interval_minutes = 0
    card.review_count = 0
    card.lapses = 0
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    service = build_service(repo)

    result = await service.review_card(1, "u1", Grade.GOOD)

    assert result is not None
    assert result["interval_minutes"] == 1440
    assert result["grade"] == "good"
    assert card.repetitions == 1
    assert card.interval_minutes == 1440
    assert card.review_count == 1
    assert card.lapses == 0
    repo.save.assert_awaited_once_with(card)


async def test_review_card_again_increments_lapses() -> None:
    card = Mock()
    card.id = 1
    card.repetitions = 2
    card.ease_factor = 2.5
    card.interval_minutes = 1440
    card.review_count = 3
    card.lapses = 1
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    service = build_service(repo)

    result = await service.review_card(1, "u1", Grade.AGAIN)

    assert result is not None
    assert card.review_count == 4
    assert card.lapses == 2
    repo.save.assert_awaited_once_with(card)


async def test_review_card_missing_returns_none() -> None:
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = None
    service = build_service(repo)

    assert await service.review_card(999, "u1", Grade.GOOD) is None
    repo.save.assert_not_called()


async def test_review_card_response_uses_interval_minutes_for_format_duration() -> None:
    card = Mock()
    card.id = 42
    card.repetitions = 3
    card.ease_factor = 2.5
    card.interval_minutes = 8640
    card.review_count = 0
    card.lapses = 0
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    service = build_service(repo)

    result = await service.review_card(42, "u1", Grade.GOOD)

    assert result is not None
    assert "interval_minutes" in result
    assert "interval_days" not in result
    assert isinstance(result["interval_minutes"], int)
    assert result["grade"] == "good"
    assert "due_at" in result


async def test_delete_card_delegates_to_repository() -> None:
    repo = AsyncMock()
    repo.delete.return_value = True
    service = build_service(repo)

    assert await service.delete_card(42, "u1") is True
    repo.delete.assert_awaited_once_with(42)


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


async def test_review_card_awards_xp_on_success() -> None:
    card = _review_card_with_deck(deck_id=5)
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    gamification_service = AsyncMock()
    gamification_service.award_card_review.return_value = 1
    service = build_service(repo, gamification_service=gamification_service)

    result = await service.review_card(1, "u1", Grade.GOOD)

    gamification_service.award_card_review.assert_awaited_once_with("u1", "1:1")
    assert result is not None
    assert result["xp_gained"] == 1
    assert "daily_goal" not in result


async def test_review_card_again_does_not_award_xp() -> None:
    card = _review_card_with_deck(deck_id=5)
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    gamification_service = AsyncMock()
    service = build_service(repo, gamification_service=gamification_service)

    result = await service.review_card(1, "u1", Grade.AGAIN)

    gamification_service.award_card_review.assert_not_called()
    assert result is not None
    assert result["xp_gained"] == 0


async def test_review_card_without_deck_still_awards_xp() -> None:
    card = _review_card_with_deck(deck_id=None)
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    gamification_service = AsyncMock()
    gamification_service.award_card_review.return_value = 1
    service = build_service(repo, gamification_service=gamification_service)

    result = await service.review_card(1, "u1", Grade.EASY)

    gamification_service.award_card_review.assert_awaited_once_with("u1", "1:1")
    assert result is not None
    assert result["xp_gained"] == 1


async def test_review_card_keeps_sm2_fields_and_counters() -> None:
    card = _review_card_with_deck(deck_id=5)
    repo = AsyncMock()
    repo.get_by_id_for_user.return_value = card
    gamification_service = AsyncMock()
    gamification_service.award_card_review.return_value = None
    service = build_service(repo, gamification_service=gamification_service)

    result = await service.review_card(1, "u1", Grade.GOOD)

    assert result is not None
    assert card.repetitions == 1
    assert card.interval_minutes == 1440
    assert card.review_count == 1
    assert card.lapses == 0
    assert card.ease_factor == pytest.approx(2.45)
    repo.save.assert_awaited_once_with(card)
