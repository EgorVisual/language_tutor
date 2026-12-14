from ai_language_tutor.domain.ai_economy.model import (
    DEFAULT_AI_ECONOMY_CONFIG,
    DEFAULT_SENTENCE_GRADING_ENABLED,
    DEFAULT_SENTENCE_GRADING_DAILY_LIMIT,
    DEFAULT_SENTENCE_GRADING_SESSION_LIMIT,
)
from ai_language_tutor.services.exercises.model import ExerciseTask, ExerciseType
from ai_language_tutor.services.exercises.service import cap_sentence_tasks, sentence_grade_result
from ai_language_tutor.domain.repositories.ai_economy_repository import _int_or, _bool_or
from ai_language_tutor.services.exercises.sentence_grading.service import sentence_grade_cache_key


def test_ai_economy_defaults() -> None:
    assert DEFAULT_AI_ECONOMY_CONFIG.sentence_grading_enabled is True
    assert DEFAULT_AI_ECONOMY_CONFIG.sentence_grading_daily_limit == 50
    assert DEFAULT_AI_ECONOMY_CONFIG.sentence_grading_session_limit == 25
    assert DEFAULT_SENTENCE_GRADING_ENABLED is True
    assert DEFAULT_SENTENCE_GRADING_DAILY_LIMIT == 50
    assert DEFAULT_SENTENCE_GRADING_SESSION_LIMIT == 25


def test_bool_or_parses_flag_values() -> None:
    assert _bool_or(None, default=True) is True
    assert _bool_or("1", default=False) is True
    assert _bool_or("true", default=False) is True
    assert _bool_or("on", default=False) is True
    assert _bool_or("0", default=True) is False
    assert _bool_or("off", default=True) is False


def test_int_or_falls_back_on_invalid() -> None:
    assert _int_or(None, default=50) == 50
    assert _int_or("7", default=50) == 7
    assert _int_or("abc", default=50) == 50


def test_sentence_grade_cache_key_is_deterministic_and_distinct() -> None:
    first = sentence_grade_cache_key("apple", "I ate an apple.", "ru")
    second = sentence_grade_cache_key("apple", "I ate an apple.", "ru")
    third = sentence_grade_cache_key("apple", "I ate an apple.", "en")
    assert first == second
    assert first != third


def test_sentence_grade_result_maps_verdict_to_correct() -> None:
    assert sentence_grade_result("correct", "h") == {
        "correct": True,
        "correct_answer": None,
        "verdict": "correct",
        "hint": "h",
        "errors": [],
        "rule": "",
        "natural_variant": None,
    }
    assert sentence_grade_result("partial", "h")["correct"] is True
    assert sentence_grade_result("incorrect", "h")["correct"] is False


def test_sentence_grade_result_maps_corrected_sentence_to_correct_answer() -> None:
    result = sentence_grade_result(
        "incorrect",
        "h",
        errors=("wrong tense",),
        rule="r",
        corrected_sentence="Fixed.",
        natural_variant="Natural.",
    )
    assert result["correct_answer"] == "Fixed."
    assert result["errors"] == ["wrong tense"]
    assert result["rule"] == "r"
    assert result["natural_variant"] == "Natural."


def _task(task_id: str, task_type: ExerciseType) -> ExerciseTask:
    return ExerciseTask(task_id=task_id, type=task_type, prompt="x", card_ids=[1])


def test_cap_sentence_tasks_limits_sentence_composition() -> None:
    tasks = [
        _task("s:1", ExerciseType.SENTENCE_COMPOSITION),
        _task("t:1", ExerciseType.TRANSLATION_CHOICE),
        _task("s:2", ExerciseType.SENTENCE_COMPOSITION),
        _task("s:3", ExerciseType.SENTENCE_COMPOSITION),
    ]
    capped = cap_sentence_tasks(tasks, 2)
    sentence = [task for task in capped if task.type is ExerciseType.SENTENCE_COMPOSITION]
    assert [task.task_id for task in sentence] == ["s:1", "s:2"]
    assert len(capped) == 3
