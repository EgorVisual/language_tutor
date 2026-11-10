from collections.abc import Callable

from httpx import AsyncClient, ASGITransport
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.activity import get_activity_log_service
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.activity.service import ActivityLogService

from api.v1.routes.activity import router as activity_router


async def _create_user(session: AsyncSession, user_id: str) -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


async def test_activity_returns_only_current_user_events(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session, "user-1")
        await _create_user(session, "user-2")
        service = ActivityLogService(session)
        await service.record_card_review("user-1", 1, "good")
        await service.record_card_review("user-2", 2, "easy")

        app = FastAPI()
        app.include_router(activity_router, prefix="/api/v1")
        app.dependency_overrides[get_activity_log_service] = lambda: service
        client = async_client_factory(app)

        response = await client.get("/api/v1/activity/")

        assert response.status_code == 200
        body = response.json()
        assert len(body) == 1
        assert body[0]["entity_id"] == "1"
        assert body[0]["payload"] == {"grade": "good"}


async def test_activity_requires_session(session_maker: async_sessionmaker[AsyncSession]) -> None:
    app = FastAPI()
    app.include_router(activity_router, prefix="/api/v1")

    async with session_maker() as session:
        app.dependency_overrides[get_activity_log_service] = lambda: ActivityLogService(session)
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]

        response = await client.get("/api/v1/activity/")

        assert response.status_code == 401
