from ai_language_tutor.domain.story.model import DEFAULT_SIZE_SPECS
from ai_language_tutor.services.stories.validation.result import Violation, ViolationType, ValidationResult
from ai_language_tutor.services.stories.validation.validator import StoryValidator


def _validate(
    sentences: list[str],
    target_words: list[str] | None = None,
    size: str = "medium",
    word_separated: bool = True,
    size_specs: dict[str, tuple[int, int, int, int]] | None = None,
) -> ValidationResult:
    validator = StoryValidator()
    return validator.validate(
        sentences,
        target_words or [],
        size,
        word_separated,
        size_specs or dict(DEFAULT_SIZE_SPECS),
    )


def _violations(result: ValidationResult, violation_type: ViolationType) -> list[Violation]:
    return [violation for violation in result.violations if violation.type == violation_type]


def test_all_target_words_present_has_no_coverage_violation() -> None:
    result = _validate(
        ["The harbour near the lighthouse was quiet."],
        target_words=["harbour", "lighthouse"],
        size="small",
    )

    assert _violations(result, ViolationType.MISSING_TARGET_WORD) == []


def test_missing_target_word_is_reported() -> None:
    result = _validate(
        ["The harbour was quiet."],
        target_words=["harbour", "lighthouse"],
        size="small",
    )

    violations = _violations(result, ViolationType.MISSING_TARGET_WORD)
    assert len(violations) == 1
    assert violations[0].details == ["lighthouse"]


def test_repeated_lemma_beyond_limit_is_reported() -> None:
    result = _validate(["The cat sat. The cat ran. The cat slept."], size="small")

    violations = _violations(result, ViolationType.LEMMA_REPEAT)
    assert len(violations) == 1
    assert "cat" in violations[0].details


def test_inflected_forms_count_as_same_lemma() -> None:
    result = _validate(["He walks. He walked. He walking."], size="small")

    violations = _violations(result, ViolationType.LEMMA_REPEAT)
    assert len(violations) == 1
    assert "walk" in violations[0].details


def test_stopwords_are_exempt_from_repeat_limit() -> None:
    result = _validate(["The man and the woman and the child played."], size="small")

    assert _violations(result, ViolationType.LEMMA_REPEAT) == []


def test_repeated_sentence_starters_are_reported() -> None:
    result = _validate(["The cat slept.", "The dog barked."], size="small")

    violations = _violations(result, ViolationType.SENTENCE_START_REPEAT)
    assert len(violations) == 1
    assert violations[0].details == ["the"]


def test_ellipsis_ending_is_reported_as_incomplete() -> None:
    result = _validate(["The cat slept..."], size="small")

    assert _violations(result, ViolationType.INCOMPLETE)


def test_meta_marker_is_reported_as_incomplete() -> None:
    result = _validate(["The cat slept. To be continued."], size="small")

    assert _violations(result, ViolationType.INCOMPLETE)


def test_volume_out_of_range_is_reported() -> None:
    result = _validate(["Hi."], size="medium")

    assert _violations(result, ViolationType.SIZE_OUT_OF_RANGE)


def test_valid_story_passes_all_checks() -> None:
    result = _validate(
        ["The cat slept.", "A dog barked."],
        target_words=["cat", "dog"],
        size="medium",
        size_specs={"medium": (3, 10, 2, 3)},
    )

    assert result.is_valid
