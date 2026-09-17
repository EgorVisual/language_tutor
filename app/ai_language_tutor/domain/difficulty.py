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
