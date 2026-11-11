from typing import Any
from datetime import date, datetime, timezone, timedelta

from sqlalchemy import select
from core.time_utils import today_msk
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.domain.user import User
from ai_language_tutor.services.gamification.service import level_for_xp
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.statistics_repository import StatisticsRepository


ACTIVITY_PERIODS: dict[str, int] = {
    "7d": 7,
    "30d": 30,
    "90d": 90,
    "365d": 365,
}


class StatisticsService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._repository = StatisticsRepository(session)
        self._card_repository = CardRepository(session)

    async def get_summary(self, user_id: str) -> dict[str, Any] | None:
        user = (await self._session.execute(select(User).where(User.id == user_id))).scalars().first()
        if user is None:
            return None
        chat = await self._repository.count_chat(user_id)
        card_stats = await self._card_repository.count_stats(None, datetime.now(timezone.utc), user_id)
        reviews = await self._repository.sum_card_reviews(user_id)
        stories_read = await self._repository.count_stories_read(user_id)
        return {
            "level": level_for_xp(user.total_xp or 0),
            "total_xp": user.total_xp or 0,
            "current_streak": user.current_streak or 0,
            "freezes_available": user.freezes_available or 0,
            "chat": chat,
            "cards": {
                "total": card_stats["total"],
                "new": card_stats["new"],
                "learning": card_stats["learning"],
                "due": card_stats["due"],
                "reviews": reviews,
            },
            "stories": {"read": stories_read},
        }

    async def get_activity(self, user_id: str, period: str) -> list[dict[str, Any]]:
        today = today_msk()
        if period == "all":
            rows = await self._repository.xp_by_day(user_id)
            if not rows:
                return []
            first_date = min(day for day, _ in rows)
            by_day = dict(rows)
            return self._fill_days(first_date, today, by_day)
        days = ACTIVITY_PERIODS[period]
        start = today - timedelta(days=days - 1)
        rows = await self._repository.xp_by_day(user_id, start)
        by_day = dict(rows)
        return self._fill_days(start, today, by_day)

    @staticmethod
    def _fill_days(start: date, end: date, by_day: dict[date, int]) -> list[dict[str, Any]]:
        points: list[dict[str, Any]] = []
        day = start
        while day <= end:
            points.append({"date": day.isoformat(), "xp": by_day.get(day, 0)})
            day += timedelta(days=1)
        return points
