from collections.abc import Callable

from httpx import AsyncClient
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.exercises import get_exercise_session_service
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.exercises.service import ExerciseSessionService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository

from api.v1.routes.exercises import router as exercises_router


async def _create_user(session: AsyncSession, user_id: str = "user-1") -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


async def _create_deck(session: AsyncSession, user_id: str = "user-1") -> int:
    result = await session.execute(Deck.__table__.insert().values(name="D", user_id=user_id))
    await session.commit()
    return int(result.inserted_primary_key[0])


async def _add_card(
    session: AsyncSession,
    deck_id: int,
    front: str,
    back: str = "back",
    translations: dict[str, str] | None = None,
    review_count: int = 0,
    lapses: int = 0,
) -> None:
    await session.execute(
        Card.__table__.insert().values(
            front=front,
            back=back,
            deck_id=deck_id,
            translations=translations or {},
            review_count=review_count,
            lapses=lapses,
        )
    )
    await session.commit()


def _build_client(session: AsyncSession, async_client_factory: Callable[[FastAPI], AsyncClient]) -> AsyncClient:
    service = ExerciseSessionService(
        card_repository=CardRepository(session),
        deck_repository=DeckRepository(session),
        gamification_service=GamificationService(session),
    )
    app = FastAPI()
    app.include_router(exercises_router, prefix="/api/v1")
    app.dependency_overrides[get_exercise_session_service] = lambda: service
    return async_client_factory(app)


async def test_get_exercise_session_builds_tasks(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=1)
        await _add_card(session, deck_id, "dog", back="собака", translations={"ru": "собака"}, review_count=1)
        client = _build_client(session, async_client_factory)

        response = await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=translation_choice&limit=2")

        assert response.status_code == 200
        body = response.json()
        assert body["session_id"]
        assert len(body["tasks"]) == 2
        assert all(task["type"] == "translation_choice" for task in body["tasks"])


async def test_get_exercise_session_empty_when_no_reviewed_cards(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=0)
        client = _build_client(session, async_client_factory)

        response = await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=translation_choice&limit=2")

        assert response.status_code == 200
        body = response.json()
        assert body["session_id"]
        assert body["tasks"] == []


async def test_get_exercise_session_404_for_foreign_deck(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session, user_id="someone-else")
        await _add_card(session, deck_id, "apple")
        client = _build_client(session, async_client_factory)

        response = await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=translation_choice")

        assert response.status_code == 404


async def test_get_exercise_session_rejects_unknown_type_and_bad_limit(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple")
        client = _build_client(session, async_client_factory)

        assert (await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=bogus")).status_code == 422
        assert (await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=mixed")).status_code == 422
        assert (await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=true_false")).status_code == 422
        assert (
            await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=translation_choice&limit=0")
        ).status_code == 422
        assert (
            await client.get(f"/api/v1/decks/{deck_id}/exercises/session?types=translation_choice&limit=26")
        ).status_code == 422


async def test_submit_answer_correct_and_incorrect(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple", back="яблоко", translations={"ru": "яблоко"}, review_count=1)
        client = _build_client(session, async_client_factory)

        session_response = await client.get(
            f"/api/v1/decks/{deck_id}/exercises/session?types=translation_choice&limit=1"
        )
        session_body = session_response.json()
        task_id = session_body["tasks"][0]["task_id"]
        session_id = session_body["session_id"]

        correct = await client.post(
            f"/api/v1/decks/{deck_id}/exercises/{session_id}/submit",
            json={"task_id": task_id, "answer": "яблоко"},
        )
        assert correct.status_code == 200
        assert correct.json()["correct"] is True

        wrong = await client.post(
            f"/api/v1/decks/{deck_id}/exercises/{session_id}/submit",
            json={"task_id": task_id, "answer": "не то"},
        )
        assert wrong.status_code == 200
        assert wrong.json()["correct"] is False
        assert wrong.json()["correct_answer"] == "яблоко"


async def test_complete_awards_xp_once(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session)
        await _add_card(session, deck_id, "apple")
        client = _build_client(session, async_client_factory)

        first = await client.post(f"/api/v1/decks/{deck_id}/exercises/sess-1/complete")
        assert first.status_code == 200
        assert first.json()["xp_gained"] == 5

        second = await client.post(f"/api/v1/decks/{deck_id}/exercises/sess-1/complete")
        assert second.status_code == 200
        assert second.json()["xp_gained"] == 0


async def test_complete_404_for_foreign_deck(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        deck_id = await _create_deck(session, user_id="someone-else")
        client = _build_client(session, async_client_factory)

        assert (await client.post(f"/api/v1/decks/{deck_id}/exercises/sess-1/complete")).status_code == 404
