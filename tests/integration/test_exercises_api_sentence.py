from datetime import datetime, timezone
from unittest.mock import AsyncMock
from collections.abc import Callable

from httpx import AsyncClient
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.exercises import get_exercise_session_service
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.ai_economy.model import AiUsage, AiSetting
from ai_language_tutor.services.exercises.service import ExerciseSessionService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.ai_economy_repository import AiEconomyRepository
from ai_language_tutor.services.exercises.sentence_grading.service import SentenceGrade, SentenceGradingError

from api.v1.routes.exercises import router as exercises_router


async def _create_user(session: AsyncSession, user_id: str = "user-1") -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


async def _create_deck(session: AsyncSession, user_id: str = "user-1") -> int:
    result = await session.execute(Deck.__table__.insert().values(name="D", user_id=user_id))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _add_card(session: AsyncSession, deck_id: int, front: str = "apple") -> int:
    result = await session.execute(
        Card.__table__.insert().values(
            front=front,
            back="яблоко",
            deck_id=deck_id,
            translations={"ru": "яблоко"},
            review_count=1,
        )
    )
    await session.commit()
    return int(result.inserted_primary_key[0])


def _build_client(
    session: AsyncSession,
    async_client_factory: Callable[[FastAPI], AsyncClient],
    grading: AsyncMock,
) -> AsyncClient:
    service = ExerciseSessionService(
        card_repository=CardRepository(session),
        deck_repository=DeckRepository(session),
        gamification_service=GamificationService(session),
        sentence_grading_service=grading,
        ai_economy_repository=AiEconomyRepository(session),
    )
    app = FastAPI()
    app.include_router(exercises_router, prefix="/api/v1")
    app.dependency_overrides[get_exercise_session_service] = lambda: service
    return async_client_factory(app)


async def _sentence_task_id(session: AsyncSession, client: AsyncClient, deck_id: int) -> tuple[str, str]:
    response = await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=sentence_composition&limit=1")
    body = response.json()
    return body["tasks"][0]["task_id"], body["session_id"]


async def test_submit_sentence_returns_verdict_and_hint(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id)
        grading = AsyncMock()
        grading.grade.return_value = SentenceGrade(verdict="partial", hint="Almost!")
        client = _build_client(session, async_client_factory, grading)

        task_id, session_id = await _sentence_task_id(session, client, deck_id)
        response = await client.post(
            f"/api/v1/decks/{deck_id}/exercises/{session_id}/submit",
            json={"task_id": task_id, "answer": "I eated an apple."},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["correct"] is True
        assert body["verdict"] == "partial"
        assert body["hint"] == "Almost!"


async def test_submit_sentence_unavailable_when_flag_off(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id)
        session.add(AiSetting(key="sentence_grading_enabled", value="0"))
        await session.commit()
        client = _build_client(session, async_client_factory, AsyncMock())

        task_id, session_id = await _sentence_task_id(session, client, deck_id)
        response = await client.post(
            f"/api/v1/decks/{deck_id}/exercises/{session_id}/submit",
            json={"task_id": task_id, "answer": "I ate an apple."},
        )

        assert response.status_code == 409


async def test_submit_sentence_unavailable_when_daily_limit_reached(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id)
        session.add(AiSetting(key="sentence_grading_daily_limit", value="1"))
        session.add(AiUsage(user_id="user-1", date=datetime.now(timezone.utc).date(), call_count=1))
        await session.commit()
        client = _build_client(session, async_client_factory, AsyncMock())

        task_id, session_id = await _sentence_task_id(session, client, deck_id)
        response = await client.post(
            f"/api/v1/decks/{deck_id}/exercises/{session_id}/submit",
            json={"task_id": task_id, "answer": "I ate an apple."},
        )

        assert response.status_code == 409


async def test_availability_reports_disabled_flag(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        session.add(AiSetting(key="sentence_grading_enabled", value="0"))
        await session.commit()
        client = _build_client(session, async_client_factory, AsyncMock())

        response = await client.get(f"/api/v1/decks/{deck_id}/exercises/availability")

        assert response.status_code == 200
        body = response.json()
        assert body["sentence_grading_enabled"] is False
        assert body["sentence_grading_available"] is False


async def test_availability_enabled_by_default(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        client = _build_client(session, async_client_factory, AsyncMock())

        response = await client.get(f"/api/v1/decks/{deck_id}/exercises/availability")

        assert response.status_code == 200
        body = response.json()
        assert body["sentence_grading_enabled"] is True
        assert body["sentence_grading_available"] is True


async def test_submit_sentence_returns_detailed_feedback(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id)
        grading = AsyncMock()
        grading.grade.return_value = SentenceGrade(
            verdict="incorrect",
            hint="Wrong usage.",
            errors=("wrong tense",),
            rule="Use past simple.",
            corrected_sentence="I ate an apple.",
            natural_variant="I had an apple.",
        )
        client = _build_client(session, async_client_factory, grading)

        task_id, session_id = await _sentence_task_id(session, client, deck_id)
        response = await client.post(
            f"/api/v1/decks/{deck_id}/exercises/{session_id}/submit",
            json={"task_id": task_id, "answer": "I eated an apple."},
        )

        assert response.status_code == 200
        body = response.json()
        assert body["correct"] is False
        assert body["verdict"] == "incorrect"
        assert body["hint"] == "Wrong usage."
        assert body["errors"] == ["wrong tense"]
        assert body["rule"] == "Use past simple."
        assert body["natural_variant"] == "I had an apple."
        assert body["correct_answer"] == "I ate an apple."


async def test_submit_sentence_llm_failure_returns_503(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id)
        grading = AsyncMock()
        grading.grade.side_effect = SentenceGradingError("boom")
        client = _build_client(session, async_client_factory, grading)

        task_id, session_id = await _sentence_task_id(session, client, deck_id)
        response = await client.post(
            f"/api/v1/decks/{deck_id}/exercises/{session_id}/submit",
            json={"task_id": task_id, "answer": "I eated an apple."},
        )

        assert response.status_code == 503
