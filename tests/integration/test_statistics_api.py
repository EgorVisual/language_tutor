from datetime import date, datetime, timezone, timedelta
from collections.abc import Callable

from httpx import AsyncClient, ASGITransport
import pytest
from fastapi import FastAPI
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from core.dependecies.statistics import get_statistics_service
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.activity import EVENT_STORY_READ, ActivityEvent
from ai_language_tutor.domain.conversation import Message, Conversation
from ai_language_tutor.domain.gamification import XpEvent
from ai_language_tutor.services.statistics.service import StatisticsService

from api.v1.routes.statistics import router as statistics_router


async def _create_user(session: AsyncSession, user_id: str = "user-1") -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


def _build_client(session: AsyncSession, async_client_factory: Callable[[FastAPI], AsyncClient]) -> AsyncClient:
    service = StatisticsService(session)
    app = FastAPI()
    app.include_router(statistics_router, prefix="/api/v1")
    app.dependency_overrides[get_statistics_service] = lambda: service
    return async_client_factory(app)


async def _seed_summary_data(session: AsyncSession, user_id: str) -> None:
    user = (await session.execute(select(User).where(User.id == user_id))).scalars().first()
    assert user is not None
    user.total_xp = 100
    user.current_streak = 3
    user.freezes_available = 2

    deck = Deck(user_id=user_id, name="Deck")
    session.add(deck)
    await session.flush()

    now = datetime.now(timezone.utc)
    session.add_all(
        [
            Card(front="a", back="a", deck_id=deck.id, review_count=5, due_at=now + timedelta(days=1)),
            Card(
                front="b",
                back="b",
                deck_id=deck.id,
                review_count=7,
                repetitions=1,
                due_at=now + timedelta(days=1),
            ),
            Card(
                front="c",
                back="c",
                deck_id=deck.id,
                review_count=0,
                interval_minutes=1,
                due_at=now - timedelta(days=1),
            ),
        ]
    )

    conv1 = Conversation(user_id=user_id, title="c1")
    conv2 = Conversation(user_id=user_id, title="c2")
    session.add_all([conv1, conv2])
    await session.flush()

    session.add_all(
        [
            Message(conversation_id=conv1.id, role="user", content="hi"),
            Message(conversation_id=conv1.id, role="assistant", content="hello"),
            Message(conversation_id=conv1.id, role="user", content="yo"),
            Message(conversation_id=conv2.id, role="user", content="a"),
            Message(conversation_id=conv2.id, role="assistant", content="b"),
        ]
    )

    session.add_all(
        [
            ActivityEvent(
                user_id=user_id, event_type=EVENT_STORY_READ, entity_id="story-1", msk_date=date(2026, 1, 10)
            ),
            ActivityEvent(
                user_id=user_id, event_type=EVENT_STORY_READ, entity_id="story-2", msk_date=date(2026, 1, 10)
            ),
            ActivityEvent(
                user_id=user_id, event_type=EVENT_STORY_READ, entity_id="story-1", msk_date=date(2026, 1, 11)
            ),
            ActivityEvent(user_id=user_id, event_type="card_review", entity_id="1", msk_date=date(2026, 1, 10)),
        ]
    )

    await session.commit()


async def test_statistics_summary_returns_progress_and_counters(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        await _seed_summary_data(session, "user-1")
        client = _build_client(session, async_client_factory)

        response = await client.get("/api/v1/statistics/")

        assert response.status_code == 200
        body = response.json()
        assert body["level"] == 2
        assert body["total_xp"] == 100
        assert body["current_streak"] == 3
        assert body["freezes_available"] == 2
        assert body["chat"] == {"dialogues": 2, "messages": 5}
        assert body["cards"] == {"total": 3, "new": 1, "learning": 2, "due": 1, "reviews": 12}
        assert body["stories"] == {"read": 2}


async def test_activity_chart_presets_and_zero_fill(
    session_maker: async_sessionmaker[AsyncSession],
    async_client_factory: Callable[[FastAPI], AsyncClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("ai_language_tutor.services.statistics.service.today_msk", lambda: date(2026, 1, 10))
    async with session_maker() as session:
        await _create_user(session)
        session.add_all(
            [
                XpEvent(
                    user_id="user-1",
                    action_type="chat_message",
                    dedup_key="d1",
                    xp_amount=5,
                    msk_date=date(2026, 1, 10),
                ),
                XpEvent(
                    user_id="user-1",
                    action_type="chat_message",
                    dedup_key="d2",
                    xp_amount=3,
                    msk_date=date(2026, 1, 10),
                ),
                XpEvent(
                    user_id="user-1", action_type="card_review", dedup_key="d3", xp_amount=10, msk_date=date(2026, 1, 5)
                ),
                XpEvent(
                    user_id="user-1",
                    action_type="story_read",
                    dedup_key="d4",
                    xp_amount=100,
                    msk_date=date(2025, 12, 1),
                ),
            ]
        )
        await session.commit()
        client = _build_client(session, async_client_factory)

        today = date(2026, 1, 10)
        for period, days in (("7d", 7), ("30d", 30), ("90d", 90), ("365d", 365)):
            response = await client.get(f"/api/v1/statistics/activity?period={period}")
            assert response.status_code == 200
            body = response.json()
            assert len(body["points"]) == days
            assert body["points"][0]["date"] == (today - timedelta(days=days - 1)).isoformat()

        response = await client.get("/api/v1/statistics/activity")
        body = response.json()
        assert len(body["points"]) == 7
        by_date = {point["date"]: point["xp"] for point in body["points"]}
        assert by_date["2026-01-04"] == 0
        assert by_date["2026-01-05"] == 10
        assert by_date["2026-01-10"] == 8

        response = await client.get("/api/v1/statistics/activity?period=all")
        body = response.json()
        assert len(body["points"]) == 41
        assert body["points"][0] == {"date": "2025-12-01", "xp": 100}
        assert body["points"][35]["date"] == "2026-01-05"
        assert body["points"][35]["xp"] == 10
        assert body["points"][40] == {"date": "2026-01-10", "xp": 8}


async def test_activity_chart_empty_state(
    session_maker: async_sessionmaker[AsyncSession],
    async_client_factory: Callable[[FastAPI], AsyncClient],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("ai_language_tutor.services.statistics.service.today_msk", lambda: date(2026, 1, 10))
    async with session_maker() as session:
        await _create_user(session)
        client = _build_client(session, async_client_factory)

        response = await client.get("/api/v1/statistics/activity?period=all")
        assert response.status_code == 200
        assert response.json()["points"] == []

        response = await client.get("/api/v1/statistics/activity")
        body = response.json()
        assert len(body["points"]) == 7
        assert all(point["xp"] == 0 for point in body["points"])


async def test_statistics_isolated_by_user(
    session_maker: async_sessionmaker[AsyncSession], async_client_factory: Callable[[FastAPI], AsyncClient]
) -> None:
    async with session_maker() as session:
        await _create_user(session, "user-1")
        await _create_user(session, "user-2")
        await _seed_summary_data(session, "user-1")

        deck_b = Deck(user_id="user-2", name="Deck B")
        session.add(deck_b)
        await session.flush()
        session.add_all(
            [
                Card(front="x", back="x", deck_id=deck_b.id, review_count=1),
                Card(front="y", back="y", deck_id=deck_b.id, review_count=1),
                Conversation(user_id="user-2", title="c-b"),
            ]
        )
        await session.commit()

        client = _build_client(session, async_client_factory)

        response = await client.get("/api/v1/statistics/")

        assert response.status_code == 200
        body = response.json()
        assert body["total_xp"] == 100
        assert body["chat"]["dialogues"] == 2
        assert body["cards"]["total"] == 3


async def test_statistics_requires_session(session_maker: async_sessionmaker[AsyncSession]) -> None:
    app = FastAPI()
    app.include_router(statistics_router, prefix="/api/v1")

    async with session_maker() as session:
        app.dependency_overrides[get_statistics_service] = lambda: StatisticsService(session)
        client = AsyncClient(transport=ASGITransport(app=app), base_url="http://test")  # type: ignore[arg-type]

        assert (await client.get("/api/v1/statistics/")).status_code == 401
        assert (await client.get("/api/v1/statistics/activity")).status_code == 401
