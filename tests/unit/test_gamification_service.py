from ai_language_tutor.domain.gamification.model import (
    DEFAULT_COEFFICIENTS,
    STORY_SIZE_COEFFICIENTS,
    XpCoefficientKey,
)
from ai_language_tutor.services.gamification.service import level_for_xp


def test_level_starts_at_one_for_zero_xp() -> None:
    assert level_for_xp(0) == 1


def test_level_is_monotonic_non_decreasing() -> None:
    previous = 0
    for xp in range(0, 5000, 37):
        current = level_for_xp(xp)
        assert current >= previous
        previous = current


def test_level_thresholds() -> None:
    assert level_for_xp(99) == 1
    assert level_for_xp(100) == 2
    assert level_for_xp(399) == 2
    assert level_for_xp(400) == 3
    assert level_for_xp(900) == 4


def test_every_coefficient_key_has_a_default() -> None:
    for key in XpCoefficientKey:
        assert key in DEFAULT_COEFFICIENTS


def test_story_sizes_map_to_story_coefficients() -> None:
    assert STORY_SIZE_COEFFICIENTS["small"] is XpCoefficientKey.STORY_SMALL
    assert STORY_SIZE_COEFFICIENTS["medium"] is XpCoefficientKey.STORY_MEDIUM
    assert STORY_SIZE_COEFFICIENTS["large"] is XpCoefficientKey.STORY_LARGE
