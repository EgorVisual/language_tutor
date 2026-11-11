from unittest.mock import Mock, AsyncMock

import pytest
from ai_language_tutor.domain.story.model import StoryStatus
from ai_language_tutor.services.stories.service import StoryService, StoryQuizNotAvailableError


def _question(answer_index: int = 0) -> dict:
    return {"question": "Q?", "options": ["a", "b", "c", "d"], "answer_index": answer_index}


def _story(questions: list[dict] | None = None) -> Mock:
    story = Mock()
    story.id = "s1"
    story.size = "medium"
    story.questions = questions if questions is not None else []
    story.status = None
    return story


def _service(story_repo: AsyncMock, gamification: AsyncMock | None = None) -> StoryService:
    return StoryService(
        story_repository=story_repo,
        card_repository=AsyncMock(),
        deck_repository=AsyncMock(),
        preset_repository=AsyncMock(),
        generator=AsyncMock(),
        card_service=Mock(),
        translator=AsyncMock(),
        gamification_service=gamification or AsyncMock(),
        activity_log_service=None,
    )


async def test_submit_quiz_all_correct_passes() -> None:
    story = _story([_question(0), _question(1)])
    story_repo = AsyncMock()
    story_repo.get_by_id_for_user.return_value = story
    gamification = AsyncMock()
    gamification.award_story_read.return_value = 25
    service = _service(story_repo, gamification)

    result = await service.submit_quiz(
        "s1",
        "u1",
        [{"question_index": 0, "option_index": 0}, {"question_index": 1, "option_index": 1}],
    )

    assert result is not None
    assert result["passed"] is True
    assert result["status"] == StoryStatus.PASSED.value
    assert result["errors"] == 0
    assert result["xp_gained"] == 25
    assert story.status == StoryStatus.PASSED.value
    gamification.award_story_read.assert_awaited_once_with("u1", "s1", "medium")


async def test_submit_quiz_one_error_still_passes() -> None:
    story = _story([_question(0), _question(1), _question(2)])
    story_repo = AsyncMock()
    story_repo.get_by_id_for_user.return_value = story
    gamification = AsyncMock()
    gamification.award_story_read.return_value = 25
    service = _service(story_repo, gamification)

    result = await service.submit_quiz(
        "s1",
        "u1",
        [
            {"question_index": 0, "option_index": 0},
            {"question_index": 1, "option_index": 3},
            {"question_index": 2, "option_index": 2},
        ],
    )

    assert result is not None
    assert result["passed"] is True
    assert result["errors"] == 1
    gamification.award_story_read.assert_awaited_once_with("u1", "s1", "medium")


async def test_submit_quiz_two_errors_fails() -> None:
    story = _story([_question(0), _question(1), _question(2), _question(3)])
    story_repo = AsyncMock()
    story_repo.get_by_id_for_user.return_value = story
    gamification = AsyncMock()
    service = _service(story_repo, gamification)

    result = await service.submit_quiz(
        "s1",
        "u1",
        [
            {"question_index": 0, "option_index": 1},
            {"question_index": 1, "option_index": 2},
            {"question_index": 2, "option_index": 2},
            {"question_index": 3, "option_index": 3},
        ],
    )

    assert result is not None
    assert result["passed"] is False
    assert result["status"] == StoryStatus.LEARNING.value
    assert result["errors"] == 2
    assert result["xp_gained"] == 0
    assert story.status == StoryStatus.LEARNING.value
    story_repo.save.assert_awaited_once_with(story)
    gamification.award_story_read.assert_not_awaited()


async def test_submit_quiz_missing_answer_counts_as_error() -> None:
    story = _story([_question(0), _question(1)])
    story_repo = AsyncMock()
    story_repo.get_by_id_for_user.return_value = story
    service = _service(story_repo)

    result = await service.submit_quiz("s1", "u1", [{"question_index": 0, "option_index": 0}])

    assert result is not None
    assert result["errors"] == 1


async def test_submit_quiz_no_questions_raises() -> None:
    story = _story([])
    story_repo = AsyncMock()
    story_repo.get_by_id_for_user.return_value = story
    service = _service(story_repo)

    with pytest.raises(StoryQuizNotAvailableError):
        await service.submit_quiz("s1", "u1", [])


async def test_submit_quiz_missing_story_returns_none() -> None:
    story_repo = AsyncMock()
    story_repo.get_by_id_for_user.return_value = None
    service = _service(story_repo)

    assert await service.submit_quiz("missing", "u1", []) is None
