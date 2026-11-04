from types import SimpleNamespace
from typing import Any
from datetime import datetime, timezone, timedelta

import pytest
from ai_language_tutor.domain.difficulty import (
    FOCUS_ANY,
    FOCUS_LOW,
    FOCUS_HARD,
    FOCUS_MEDIUM,
    again_rank,
    again_percent,
    classify_again,
    difficulty_rank,
    classify_difficulty,
)
from ai_language_tutor.services.cards.utils.session_ordering import order_session


_BASE_DUE = datetime(2026, 1, 1, tzinfo=timezone.utc)


def make_card(
    difficulty: int | None,
    repetitions: int = 0,
    interval_minutes: int = 0,
    due_offset: int = 0,
    review_count: int = 0,
    lapses: int = 0,
) -> Any:
    return SimpleNamespace(
        difficulty=difficulty,
        repetitions=repetitions,
        interval_minutes=interval_minutes,
        due_at=_BASE_DUE + timedelta(minutes=due_offset),
        review_count=review_count,
        lapses=lapses,
    )


@pytest.mark.parametrize(
    ("difficulty", "expected"),
    [
        (None, "none"),
        (0, "none"),
        (1, "low"),
        (3, "low"),
        (4, "medium"),
        (7, "medium"),
        (8, "hard"),
        (10, "hard"),
    ],
)
def test_classify_difficulty_boundaries(difficulty: int | None, expected: str) -> None:
    assert classify_difficulty(difficulty) == expected


@pytest.mark.parametrize(
    ("focus", "difficulty", "expected"),
    [
        (FOCUS_ANY, 9, 0),
        (FOCUS_ANY, None, 0),
        (FOCUS_HARD, 9, 0),
        (FOCUS_HARD, 5, 1),
        (FOCUS_HARD, 2, 2),
        (FOCUS_HARD, None, 3),
        (FOCUS_MEDIUM, 5, 0),
        (FOCUS_MEDIUM, 2, 1),
        (FOCUS_MEDIUM, None, 2),
        (FOCUS_MEDIUM, 9, 3),
        (FOCUS_LOW, 2, 0),
        (FOCUS_LOW, None, 1),
        (FOCUS_LOW, 5, 2),
        (FOCUS_LOW, 9, 3),
    ],
)
def test_difficulty_rank_table(focus: str, difficulty: int | None, expected: int) -> None:
    assert difficulty_rank(difficulty, focus) == expected


def test_order_session_any_keeps_order() -> None:
    cards = [make_card(2), make_card(9), make_card(None)]

    assert order_session(cards, FOCUS_ANY) == cards


def test_order_session_empty_list() -> None:
    assert order_session([], FOCUS_HARD) == []


def test_order_session_hard_descending_bands() -> None:
    low = make_card(2)
    hard = make_card(9)
    medium = make_card(5)

    assert order_session([low, hard, medium], FOCUS_HARD) == [hard, medium, low]


def test_order_session_medium_puts_hard_last() -> None:
    hard = make_card(9)
    medium = make_card(6)
    low = make_card(2)

    assert order_session([hard, medium, low], FOCUS_MEDIUM) == [medium, low, hard]


def test_order_session_low_puts_medium_and_hard_last() -> None:
    hard = make_card(9)
    medium = make_card(6)
    low = make_card(2)

    assert order_session([hard, medium, low], FOCUS_LOW) == [low, medium, hard]


def test_order_session_unscored_cards_go_last() -> None:
    unscored = make_card(None)
    hard = make_card(9)
    medium = make_card(5)

    assert order_session([unscored, medium, hard], FOCUS_HARD) == [hard, medium, unscored]


def test_order_session_interleaves_categories_within_rank() -> None:
    new1 = make_card(9, repetitions=0, interval_minutes=0)
    new2 = make_card(9, repetitions=0, interval_minutes=0)
    learning1 = make_card(9, repetitions=0, interval_minutes=10)
    learning2 = make_card(9, repetitions=3, interval_minutes=100)

    result = order_session([new1, new2, learning1, learning2], FOCUS_HARD)

    assert result == [new1, learning1, new2, learning2]


def test_order_session_sorts_within_category_by_due_at() -> None:
    later = make_card(9, repetitions=3, interval_minutes=100, due_offset=10)
    earlier = make_card(9, repetitions=3, interval_minutes=100, due_offset=0)

    assert order_session([later, earlier], FOCUS_HARD) == [earlier, later]


@pytest.mark.parametrize(
    ("review_count", "lapses", "expected"),
    [
        (5, 2, 40),
        (3, 1, 33),
        (0, 5, None),
        (5, 0, 0),
    ],
)
def test_again_percent(review_count: int, lapses: int, expected: int | None) -> None:
    assert again_percent(review_count, lapses) == expected


@pytest.mark.parametrize(
    ("again_percent_value", "expected"),
    [
        (None, "none"),
        (0, "low"),
        (14, "low"),
        (15, "medium"),
        (39, "medium"),
        (40, "hard"),
        (100, "hard"),
    ],
)
def test_classify_again_boundaries(again_percent_value: int | None, expected: str) -> None:
    assert classify_again(again_percent_value) == expected


@pytest.mark.parametrize(
    ("focus", "again_percent_value", "expected"),
    [
        (FOCUS_ANY, 60, 0),
        (FOCUS_ANY, None, 0),
        (FOCUS_HARD, 60, 0),
        (FOCUS_HARD, 20, 1),
        (FOCUS_HARD, 5, 2),
        (FOCUS_HARD, None, 3),
        (FOCUS_MEDIUM, 20, 0),
        (FOCUS_MEDIUM, 5, 1),
        (FOCUS_MEDIUM, None, 2),
        (FOCUS_MEDIUM, 60, 3),
        (FOCUS_LOW, 5, 0),
        (FOCUS_LOW, None, 1),
        (FOCUS_LOW, 20, 2),
        (FOCUS_LOW, 60, 3),
    ],
)
def test_again_rank_table(focus: str, again_percent_value: int | None, expected: int) -> None:
    assert again_rank(again_percent_value, focus) == expected


def test_order_session_hard_orders_same_difficulty_by_again_percent() -> None:
    high_again = make_card(9, repetitions=1, interval_minutes=1440, review_count=5, lapses=3)
    low_again = make_card(9, repetitions=1, interval_minutes=1440, review_count=5, lapses=1)

    assert order_session([low_again, high_again], FOCUS_HARD) == [high_again, low_again]
