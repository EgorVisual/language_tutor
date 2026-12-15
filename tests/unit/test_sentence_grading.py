import json
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from ai_language_tutor.services.exercises.sentence_grading import service as grading_module
from ai_language_tutor.services.exercises.sentence_grading.service import (
    SentenceGrade,
    SentenceGradingError,
)
from ai_language_tutor.services.exercises.sentence_grading.openrouter_sentence_grading import (
    OpenRouterSentenceGradingService,
)


_MODULE = "ai_language_tutor.services.exercises.sentence_grading.openrouter_sentence_grading.openrouter_client"


def _completion(content: str) -> SimpleNamespace:
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def _patch_client(
    monkeypatch: pytest.MonkeyPatch,
    content: str | None = None,
    exc: Exception | None = None,
) -> AsyncMock:
    client = AsyncMock()
    if exc is not None:
        client.chat.completions.create.side_effect = exc
    else:
        client.chat.completions.create.return_value = _completion(content or "")
    monkeypatch.setattr(_MODULE, client)
    return client


async def test_grade_returns_correct_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, '{"verdict": "correct", "hint": "Well done!"}')
    result = await OpenRouterSentenceGradingService().grade("apple", "I ate an apple.", "ru")
    assert result == SentenceGrade(verdict="correct", hint="Well done!")


async def test_grade_returns_partial_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, '{"verdict": "partial", "hint": "Check the form."}')
    result = await OpenRouterSentenceGradingService().grade("apple", "I eated an apple.", "ru")
    assert result == SentenceGrade(verdict="partial", hint="Check the form.")


async def test_grade_returns_incorrect_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, '{"verdict": "incorrect", "hint": "Wrong usage."}')
    result = await OpenRouterSentenceGradingService().grade("apple", "I like dogs.", "ru")
    assert result == SentenceGrade(verdict="incorrect", hint="Wrong usage.")


async def test_grade_tolerates_surrounding_text(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, 'Here you go: ```json\n{"verdict": "correct", "hint": "ok"}\n```')
    result = await OpenRouterSentenceGradingService().grade("apple", "I ate an apple.", "ru")
    assert result == SentenceGrade(verdict="correct", hint="ok")


async def test_grade_raises_on_invalid_verdict(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, '{"verdict": "maybe", "hint": "x"}')
    with pytest.raises(SentenceGradingError):
        await OpenRouterSentenceGradingService().grade("apple", "I ate an apple.", "ru")


async def test_grade_raises_on_llm_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, exc=RuntimeError("network down"))
    with pytest.raises(SentenceGradingError):
        await OpenRouterSentenceGradingService().grade("apple", "I ate an apple.", "ru")


async def test_grade_parses_extended_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(
        monkeypatch,
        json.dumps(
            {
                "verdict": "incorrect",
                "hint": "Wrong usage.",
                "errors": ["wrong tense", "missing article"],
                "rule": "Use past simple.",
                "corrected_sentence": "I ate an apple.",
                "natural_variant": "I had an apple.",
            }
        ),
    )
    result = await OpenRouterSentenceGradingService().grade("apple", "I eated an apple.", "ru")
    assert result == SentenceGrade(
        verdict="incorrect",
        hint="Wrong usage.",
        errors=("wrong tense", "missing article"),
        rule="Use past simple.",
        corrected_sentence="I ate an apple.",
        natural_variant="I had an apple.",
    )


async def test_grade_defaults_missing_optional_fields(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, '{"verdict": "correct", "hint": "ok"}')
    result = await OpenRouterSentenceGradingService().grade("apple", "I ate an apple.", "ru")
    assert result.errors == ()
    assert result.rule == ""
    assert result.corrected_sentence == ""
    assert result.natural_variant is None


async def test_grade_caps_errors_to_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(
        monkeypatch,
        json.dumps(
            {
                "verdict": "partial",
                "hint": "Check.",
                "errors": ["a", "b", "c", "d"],
                "rule": "",
                "corrected_sentence": "ok",
                "natural_variant": None,
            }
        ),
    )
    result = await OpenRouterSentenceGradingService().grade("apple", "I eated an apple.", "ru")
    assert result.errors == ("a", "b", "c")


async def test_grade_non_list_errors_becomes_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, '{"verdict": "incorrect", "hint": "x", "errors": "not a list"}')
    result = await OpenRouterSentenceGradingService().grade("apple", "I like dogs.", "ru")
    assert result.errors == ()


async def test_grade_raises_on_invalid_json(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_client(monkeypatch, "not json at all")
    with pytest.raises(SentenceGradingError):
        await OpenRouterSentenceGradingService().grade("apple", "I ate an apple.", "ru")


def test_cache_key_changes_with_prompt_version(monkeypatch: pytest.MonkeyPatch) -> None:
    first = grading_module.sentence_grade_cache_key("apple", "I ate an apple.", "ru")
    monkeypatch.setattr(grading_module, "PROMPT_VERSION", "sentence_grading_v3")
    second = grading_module.sentence_grade_cache_key("apple", "I ate an apple.", "ru")

    assert first != second
