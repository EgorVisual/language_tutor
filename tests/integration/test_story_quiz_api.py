from unittest.mock import Mock, AsyncMock
from collections.abc import Callable

from httpx import AsyncClient
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.stories import get_story_service
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.story import Story
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.stories.service import StoryService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.story_repository import StoryRepository
from ai_language_tutor.domain.repositories.story_preset_repository import StoryPresetRepository

from api.v1.routes.stories import router as stories_router


def _questions(count: int = 2) -> list[dict]:
    return [{"question": f"Q{i}?", "options": ["a", "b", "c", "d"], "answer_index": 0} for i in range(count)]


async def _create_user_and_story(
    session: AsyncSession, user_id: str = "user-1", questions: list[dict] | None = None
) -> str:
    user = User(id=user_id, email=f"{user_id}@example.com", password_hash="x")  # noqa: S106
    session.add(user)
    await session.flush()
    deck = Deck(name="Deck", language="en", user_id=user_id)
    session.add(deck)
    await session.flush()
    story = Story(
        deck_id=deck.id,
        title="Story",
        size="medium",
        level=3,
        language="en",
        questions=questions if questions is not None else _questions(),
    )
    session.add(story)
    await session.commit()
    return story.id  # type: ignore[no-any-return]


def _build_client(session: AsyncSession, async_client_factory: Callable[[FastAPI], AsyncClient]) -> AsyncClient:
    gamification = GamificationService(session)
    card_repository = CardRepository(session)
    deck_repository = DeckRepository(session)
    card_service = CardService(
        card_repository,
        deck_repository=deck_repository,
        translator=Mock(),
        gamification_service=gamification,
    )
    story_service = StoryService(
        story_repository=StoryRepository(session),
        card_repository=card_repository,
        deck_repository=deck_repository,
        preset_repository=StoryPresetRepository(session),
        generator=AsyncMock(),
        card_service=card_service,
        translator=Mock(),
        gamification_service=gamification,
        activity_log_service=ActivityLogService(session),
    )
    app = FastAPI()
    app.include_router(stories_router, prefix="/api/v1")
    app.dependency_overrides[get_story_service] = lambda: story_service
    return async_client_factory(app)


async def test_submit_quiz_pass_awards_xp_and_status(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        story_id = await _create_user_and_story(session)
        client = _build_client(session, async_client_factory)

        response = await client.post(
            f"/api/v1/stories/{story_id}/quiz/submit",
            json={"answers": [{"question_index": 0, "option_index": 0}, {"question_index": 1, "option_index": 0}]},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["passed"] is True
        assert body["status"] == "passed"
        assert body["errors"] == 0
        assert body["xp_gained"] == 25


async def test_submit_quiz_fail_sets_learning_without_xp(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        story_id = await _create_user_and_story(session, questions=_questions(3))
        client = _build_client(session, async_client_factory)

        response = await client.post(
            f"/api/v1/stories/{story_id}/quiz/submit",
            json={
                "answers": [
                    {"question_index": 0, "option_index": 1},
                    {"question_index": 1, "option_index": 2},
                    {"question_index": 2, "option_index": 0},
                ]
            },
        )

        assert response.status_code == 200
        body = response.json()
        assert body["passed"] is False
        assert body["status"] == "learning"
        assert body["errors"] == 2
        assert body["xp_gained"] == 0


async def test_submit_quiz_xp_is_idempotent(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        story_id = await _create_user_and_story(session)
        client = _build_client(session, async_client_factory)
        payload = {"answers": [{"question_index": 0, "option_index": 0}, {"question_index": 1, "option_index": 0}]}

        first = await client.post(f"/api/v1/stories/{story_id}/quiz/submit", json=payload)
        second = await client.post(f"/api/v1/stories/{story_id}/quiz/submit", json=payload)

        assert first.json()["xp_gained"] == 25
        assert second.json()["xp_gained"] == 0
        assert second.json()["passed"] is True
        assert second.json()["status"] == "passed"


async def test_submit_quiz_no_questions_returns_422(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        story_id = await _create_user_and_story(session, questions=[])
        client = _build_client(session, async_client_factory)

        response = await client.post(f"/api/v1/stories/{story_id}/quiz/submit", json={"answers": []})

        assert response.status_code == 422


async def test_get_story_returns_questions_without_answer_index(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        story_id = await _create_user_and_story(session)
        client = _build_client(session, async_client_factory)

        response = await client.get(f"/api/v1/stories/{story_id}")

        assert response.status_code == 200
        questions = response.json()["questions"]
        assert len(questions) == 2
        for question in questions:
            assert set(question.keys()) == {"question", "options"}
            assert len(question["options"]) == 4
