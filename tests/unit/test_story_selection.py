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


def test_again_ratio_bucket_has_highest_priority() -> None:
    reviewed = make_card(1, "reviewed", lapses=1, review_count=4)
    new_card = make_card(2, "newbie", review_count=0, created_at=datetime(2025, 1, 1, tzinfo=timezone.utc))

    assert select_target_words([new_card, reviewed], "small") == ["reviewed", "newbie"]


def test_words_sorted_by_descending_again_ratio() -> None:
    low = make_card(1, "low", lapses=1, review_count=4)
    high = make_card(2, "high", lapses=3, review_count=4)
    mid = make_card(3, "mid", lapses=2, review_count=4)

    assert select_target_words([low, high, mid], "small") == ["high", "mid", "low"]


def test_equal_ratio_tie_broken_by_lapses() -> None:
    fewer_lapses = make_card(1, "fewer", lapses=1, review_count=2)
    more_lapses = make_card(2, "more", lapses=3, review_count=6)

    assert select_target_words([fewer_lapses, more_lapses], "small") == ["more", "fewer"]


def test_new_cards_fill_after_again_ratio() -> None:
    reviewed = make_card(1, "reviewed", lapses=2, review_count=3)
    older_new = make_card(2, "older_new", review_count=0, created_at=datetime(2024, 1, 1, tzinfo=timezone.utc))
    newer_new = make_card(3, "newer_new", review_count=0, created_at=datetime(2025, 6, 1, tzinfo=timezone.utc))

    assert select_target_words([older_new, reviewed, newer_new], "small") == [
        "reviewed",
        "newer_new",
        "older_new",
    ]


def test_new_cards_ordered_by_recency() -> None:
    older = make_card(1, "older", review_count=0, created_at=datetime(2024, 1, 1, tzinfo=timezone.utc))
    newer = make_card(2, "newer", review_count=0, created_at=datetime(2025, 6, 1, tzinfo=timezone.utc))

    assert select_target_words([older, newer], "small") == ["newer", "older"]


def test_reviewed_hard_cards_sorted_by_ratio_not_ease() -> None:
    high_ratio = make_card(1, "high_ratio", lapses=4, review_count=4, ease_factor=2.2)
    low_ratio = make_card(2, "low_ratio", lapses=1, review_count=4, ease_factor=1.5)

    assert select_target_words([low_ratio, high_ratio], "small") == ["high_ratio", "low_ratio"]


def test_stable_card_with_reviews_is_included_when_deck_is_small() -> None:
    card = make_card(1, "stable", review_count=5, lapses=0, ease_factor=2.6)

    assert select_target_words([card], "small") == ["stable"]


def test_quota_limits_number_of_target_words() -> None:
    cards = [make_card(i, f"err{i}", lapses=10 - i, review_count=5) for i in range(10)]

    assert len(select_target_words(cards, "small")) == 5
    assert len(select_target_words(cards, "medium")) == 10
    assert len(select_target_words(cards, "large")) == 10


def test_custom_word_quotas_override_defaults() -> None:
    cards = [make_card(i, f"w{i}", lapses=10 - i, review_count=5) for i in range(10)]

    assert len(select_target_words(cards, "small", {"small": 2, "medium": 3, "large": 4})) == 2


def test_empty_deck_returns_no_words() -> None:
    assert select_target_words([], "medium") == []


def test_word_is_not_duplicated_across_buckets() -> None:
    card = make_card(1, "both", lapses=2, review_count=3, ease_factor=1.5)

    assert select_target_words([card], "medium") == ["both"]
