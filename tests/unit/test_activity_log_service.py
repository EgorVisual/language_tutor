from datetime import timedelta

from sqlalchemy import func, select
from core.time_utils import today_msk
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.activity import ActivityEvent
from ai_language_tutor.services.activity.service import ActivityLogService


async def _count(session: AsyncSession) -> int:
    return int((await session.execute(select(func.count()).select_from(ActivityEvent))).scalar_one())


async def test_record_card_review_creates_event(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = ActivityLogService(session)
        await service.record_card_review("user-1", 42, "good")

    async with session_maker() as session:
        events = (await session.execute(select(ActivityEvent).where(ActivityEvent.user_id == "user-1"))).scalars().all()
        assert len(events) == 1
        assert events[0].event_type == "card_review"
        assert events[0].entity_id == "42"
        assert events[0].payload == {"grade": "good"}


async def test_record_story_read_creates_event(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = ActivityLogService(session)
        await service.record_story_read("user-1", "story-1")

    async with session_maker() as session:
        events = (await session.execute(select(ActivityEvent))).scalars().all()
        assert len(events) == 1
        assert events[0].event_type == "story_read"
        assert events[0].entity_id == "story-1"
        assert events[0].payload == {}


async def test_repeated_review_is_not_deduplicated(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = ActivityLogService(session)
        await service.record_card_review("user-1", 42, "good")
        await service.record_card_review("user-1", 42, "good")

    async with session_maker() as session:
        assert await _count(session) == 2


async def test_list_events_is_scoped_to_user(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = ActivityLogService(session)
        await service.record_card_review("user-a", 1, "good")
        await service.record_card_review("user-b", 2, "easy")

        assert [event["entity_id"] for event in await service.list_events("user-a")] == ["1"]
        assert [event["entity_id"] for event in await service.list_events("user-b")] == ["2"]


async def test_list_events_filters_by_event_type(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = ActivityLogService(session)
        await service.record_card_review("user-1", 1, "good")
        await service.record_story_read("user-1", "s1")

        card_events = await service.list_events("user-1", event_type="card_review")

        assert [event["entity_id"] for event in card_events] == ["1"]


async def test_list_events_filters_by_date_range(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = ActivityLogService(session)
        await service.record_card_review("user-1", 1, "good")

        today = today_msk()

        assert len(await service.list_events("user-1", msk_date_from=today, msk_date_to=today)) == 1
        assert len(await service.list_events("user-1", msk_date_from=today + timedelta(days=1))) == 0
