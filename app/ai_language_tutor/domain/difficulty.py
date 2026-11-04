from typing import Any

from sqlalchemy import case
from ai_language_tutor.domain.models.card import Card


FOCUS_ANY = "any"
FOCUS_HARD = "hard"
FOCUS_MEDIUM = "medium"
FOCUS_LOW = "low"

VALID_FOCUSES: tuple[str, ...] = (FOCUS_ANY, FOCUS_HARD, FOCUS_MEDIUM, FOCUS_LOW)

HARD_MIN = 8
MEDIUM_MIN = 4
LOW_MIN = 1

AGAIN_HARD_MIN = 40
AGAIN_MEDIUM_MIN = 15

_RANKS: dict[str, dict[str, int]] = {
    FOCUS_HARD: {"hard": 0, "medium": 1, "low": 2, "none": 3},
    FOCUS_MEDIUM: {"medium": 0, "low": 1, "none": 2, "hard": 3},
    FOCUS_LOW: {"low": 0, "none": 1, "medium": 2, "hard": 3},
}

_RANK_ANY = 0


def classify_difficulty(difficulty: int | None) -> str:
    if difficulty is None or difficulty < LOW_MIN:
        return "none"
    if difficulty >= HARD_MIN:
        return "hard"
    if difficulty >= MEDIUM_MIN:
        return "medium"
    return "low"


def difficulty_rank(difficulty: int | None, focus: str) -> int:
    if focus == FOCUS_ANY:
        return _RANK_ANY
    ranks = _RANKS.get(focus, _RANKS[FOCUS_HARD])
    return ranks[classify_difficulty(difficulty)]


def difficulty_rank_expression(focus: str) -> Any | None:
    if focus == FOCUS_ANY:
        return None
    ranks = _RANKS.get(focus, _RANKS[FOCUS_HARD])
    return case(
        (Card.difficulty >= HARD_MIN, ranks["hard"]),
        (Card.difficulty >= MEDIUM_MIN, ranks["medium"]),
        (Card.difficulty >= LOW_MIN, ranks["low"]),
        else_=ranks["none"],
    )


def again_percent(review_count: int, lapses: int) -> int | None:
    if review_count <= 0:
        return None
    return round(lapses / review_count * 100)


def classify_again(again_percent: int | None) -> str:
    if again_percent is None:
        return "none"
    if again_percent >= AGAIN_HARD_MIN:
        return "hard"
    if again_percent >= AGAIN_MEDIUM_MIN:
        return "medium"
    return "low"


def again_rank(again_percent: int | None, focus: str) -> int:
    if focus == FOCUS_ANY:
        return _RANK_ANY
    ranks = _RANKS.get(focus, _RANKS[FOCUS_HARD])
    return ranks[classify_again(again_percent)]


def again_rank_expression(focus: str) -> Any | None:
    if focus == FOCUS_ANY:
        return None
    ranks = _RANKS.get(focus, _RANKS[FOCUS_HARD])
    pct = case(
        (Card.review_count > 0, Card.lapses * 100.0 / Card.review_count),
        else_=None,
    )
    return case(
        (pct >= AGAIN_HARD_MIN, ranks["hard"]),
        (pct >= AGAIN_MEDIUM_MIN, ranks["medium"]),
        (pct >= 0, ranks["low"]),
        else_=ranks["none"],
    )
