import json
from unittest.mock import Mock, AsyncMock

import pytest
from ai_language_tutor.services.stories.generation.generator import StoryRequest, GeneratedStory
from ai_language_tutor.services.stories.generation.openrouter_generator import OpenRouterStoryGenerator


def _story_json(questions: list[dict] | None = None) -> str:
    payload = {
        "title": "A story",
        "sentences": [{"text": "Hi.", "translation": "Привет."}],
        "questions": questions if questions is not None else [],
    }
    return json.dumps(payload)


def _question(question: str = "Q?", options: list[str] | None = None, answer_index: int = 0) -> dict:
    return {"question": question, "options": options or ["a", "b", "c", "d"], "answer_index": answer_index}


def _completion(content: str) -> Mock:
    return Mock(choices=[Mock(message=Mock(content=content))])


async def _generate(
    monkeypatch: pytest.MonkeyPatch,
    contents: list[str],
    question_count: int,
    max_attempts: int = 3,
) -> tuple[GeneratedStory | None, AsyncMock]:
    create = AsyncMock(side_effect=[_completion(content) for content in contents])
    client = Mock()
    client.chat.completions.create = create
    monkeypatch.setattr("ai_language_tutor.services.stories.generation.openrouter_generator.openrouter_client", client)
    generator = OpenRouterStoryGenerator(max_attempts=max_attempts)
    story = await generator.generate(StoryRequest(level=3, size="small", question_count=question_count))
    return story, create


async def test_parse_valid_questions(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(
        monkeypatch,
        [_story_json([_question(), _question(question="Q2?", answer_index=1)])],
        question_count=2,
    )

    assert story is not None
    assert story.title == "A story"
    assert len(story.questions) == 2
    correct_options = ["a", "b"]
    for question, correct in zip(story.questions, correct_options):
        assert 0 <= question.answer_index <= 3
        assert question.options[question.answer_index] == correct
        assert len(question.options) == 4


async def test_parse_shuffles_correct_answer_position(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(
        monkeypatch,
        [_story_json([_question(answer_index=0)] * 5)],
        question_count=5,
    )

    assert story is not None
    for question in story.questions:
        assert 0 <= question.answer_index <= 3
        assert question.options[question.answer_index] == "a"


async def test_parse_rejects_wrong_question_count(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(monkeypatch, [_story_json([_question()])], question_count=2)

    assert story is None


async def test_parse_rejects_wrong_option_count(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(monkeypatch, [_story_json([_question(options=["a", "b", "c"])])], question_count=1)

    assert story is None


async def test_parse_rejects_invalid_answer_index(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(monkeypatch, [_story_json([_question(answer_index=4)])], question_count=1)

    assert story is None


async def test_parse_rejects_missing_questions(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(monkeypatch, [_story_json([])], question_count=2)

    assert story is None


async def test_parse_rejects_empty_option(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(
        monkeypatch,
        [_story_json([_question(options=["a", "", "c", "d"])])],
        question_count=1,
    )

    assert story is None


async def test_parse_rejects_non_int_answer_index(monkeypatch: pytest.MonkeyPatch) -> None:
    raw = _story_json([{"question": "Q?", "options": ["a", "b", "c", "d"], "answer_index": "0"}])

    story, _ = await _generate(monkeypatch, [raw], question_count=1)

    assert story is None


async def test_parse_zero_question_count_returns_empty_questions(monkeypatch: pytest.MonkeyPatch) -> None:
    story, _ = await _generate(monkeypatch, [_story_json([])], question_count=0)

    assert story is not None
    assert story.questions == []


async def test_generate_retries_until_valid(monkeypatch: pytest.MonkeyPatch) -> None:
    story, create = await _generate(
        monkeypatch,
        [
            _story_json([_question(options=["a", "b", "c"])]),
            _story_json([_question()]),
        ],
        question_count=1,
    )

    assert story is not None
    assert len(story.questions) == 1
    assert create.await_count == 2


async def test_generate_returns_none_when_all_attempts_invalid(monkeypatch: pytest.MonkeyPatch) -> None:
    story, create = await _generate(monkeypatch, [_story_json([])] * 3, question_count=1)

    assert story is None
    assert create.await_count == 3


async def test_generate_passes_temperature_from_request(monkeypatch: pytest.MonkeyPatch) -> None:
    create = AsyncMock(return_value=_completion(_story_json([])))
    client = Mock()
    client.chat.completions.create = create
    monkeypatch.setattr("ai_language_tutor.services.stories.generation.openrouter_generator.openrouter_client", client)
    generator = OpenRouterStoryGenerator(max_attempts=1)

    await generator.generate(StoryRequest(level=3, size="small", temperature=0.42))

    assert create.call_args.kwargs["temperature"] == 0.42


async def test_generate_uses_default_temperature(monkeypatch: pytest.MonkeyPatch) -> None:
    create = AsyncMock(return_value=_completion(_story_json([])))
    client = Mock()
    client.chat.completions.create = create
    monkeypatch.setattr("ai_language_tutor.services.stories.generation.openrouter_generator.openrouter_client", client)
    generator = OpenRouterStoryGenerator(max_attempts=1)

    await generator.generate(StoryRequest(level=3, size="small"))

    assert create.call_args.kwargs["temperature"] == 0.9
