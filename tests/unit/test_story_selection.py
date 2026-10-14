from datetime import datetime, timezone
from unittest.mock import Mock

from ai_language_tutor.services.stories.selection import select_target_words


def make_card(
    card_id: int,
    front: str,
    *,
    lapses: int = 0,
    review_count: int = 1,
    ease_factor: float = 2.5,
    created_at: datetime | None = None,
) -> Mock:
    card = Mock()
    card.id = card_id
    card.front = front
    card.lapses = lapses
    card.review_count = review_count
    card.ease_factor = ease_factor
    card.created_at = created_at or datetime(2024, 1, 1, tzinfo=timezone.utc)
    return card


def test_errors_bucket_has_highest_priority() -> None:
    error_card = make_card(1, "errored", lapses=3, review_count=3)
    new_card = make_card(2, "newbie", review_count=0, created_at=datetime(2025, 1, 1, tzinfo=timezone.utc))

    assert select_target_words([new_card, error_card], "small") == ["errored", "newbie"]


def test_new_cards_come_before_hard_cards() -> None:
    new_card = make_card(1, "fresh", review_count=0, ease_factor=2.5)
    hard_card = make_card(2, "tough", review_count=4, ease_factor=1.8)

    assert select_target_words([hard_card, new_card], "small") == ["fresh", "tough"]


def test_hard_bucket_selected_by_low_ease_factor() -> None:
    easier = make_card(1, "easier", review_count=2, ease_factor=2.1)
    hardest = make_card(2, "hardest", review_count=2, ease_factor=1.6)

    assert select_target_words([easier, hardest], "small") == ["hardest", "easier"]


def test_cards_above_ease_threshold_are_excluded() -> None:
    card = make_card(1, "stable", review_count=5, ease_factor=2.6)

    assert select_target_words([card], "small") == []


def test_quota_limits_number_of_target_words() -> None:
    cards = [make_card(i, f"err{i}", lapses=10 - i, review_count=5) for i in range(10)]

    assert len(select_target_words(cards, "small")) == 6
    assert len(select_target_words(cards, "medium")) == 10
    assert len(select_target_words(cards, "large")) == 10


def test_empty_deck_returns_no_words() -> None:
    assert select_target_words([], "medium") == []


def test_word_is_not_duplicated_across_buckets() -> None:
    card = make_card(1, "both", lapses=2, review_count=3, ease_factor=1.5)

    assert select_target_words([card], "medium") == ["both"]


def test_new_cards_ordered_by_recency() -> None:
    older = make_card(1, "older", review_count=0, created_at=datetime(2024, 1, 1, tzinfo=timezone.utc))
    newer = make_card(2, "newer", review_count=0, created_at=datetime(2025, 6, 1, tzinfo=timezone.utc))

    assert select_target_words([older, newer], "small") == ["newer", "older"]
