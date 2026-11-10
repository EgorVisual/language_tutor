from collections.abc import Callable

from httpx import AsyncClient
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.user import User
from core.dependecies.gamification import get_gamification_service
from ai_language_tutor.services.gamification.service import GamificationService

from api.v1.routes.gamification import router as gamification_router


async def _create_user(session: AsyncSession, user_id: str = "user-1") -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


def _build_client(session: AsyncSession, async_client_factory: Callable[[FastAPI], AsyncClient]) -> AsyncClient:
    service = GamificationService(session)
    app = FastAPI()
    app.include_router(gamification_router, prefix="/api/v1")
    app.dependency_overrides[get_gamification_service] = lambda: service
    return async_client_factory(app)


async def test_get_gamification_returns_defaults(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        client = _build_client(session, async_client_factory)

        response = await client.get("/api/v1/gamification/")

        assert response.status_code == 200
        body = response.json()
        assert body["total_xp"] == 0
        assert body["level"] == 1
        assert body["current_streak"] == 0
        assert body["freezes_available"] == 1
        assert body["daily_goal"]["goal"] == 20
        assert body["daily_goal"]["xp_today"] == 0
        assert body["daily_goal"]["reached"] is False


async def test_put_daily_goal_persists(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        client = _build_client(session, async_client_factory)

        response = await client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 20})

        assert response.status_code == 200
        assert response.json()["daily_goal"]["goal"] == 20

        follow_up = await client.get("/api/v1/gamification/")
        assert follow_up.json()["daily_goal"]["goal"] == 20


async def test_put_daily_goal_can_remove(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        client = _build_client(session, async_client_factory)
        await client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 20})

        response = await client.put("/api/v1/gamification/daily-goal", json={"daily_goal": None})

        assert response.status_code == 200
        assert response.json()["daily_goal"]["goal"] is None


async def test_put_daily_goal_rejects_out_of_range(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        client = _build_client(session, async_client_factory)

        assert (await client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 0})).status_code == 422
        assert (await client.put("/api/v1/gamification/daily-goal", json={"daily_goal": 501})).status_code == 422
