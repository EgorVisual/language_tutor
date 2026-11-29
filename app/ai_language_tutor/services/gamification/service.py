from math import sqrt, floor
from typing import Any
from datetime import date, timedelta

from sqlalchemy import func, select
from core.time_utils import today_msk
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.gamification.model import (
    ACTION_STORY_READ,
    ACTION_CARD_REVIEW,
    ACTION_CHAT_MESSAGE,
    DEFAULT_COEFFICIENTS,
    ACTION_EXERCISE_SESSION,
    STORY_SIZE_COEFFICIENTS,
    XpEvent,
    XpCoefficient,
    XpCoefficientKey,
)


LEVEL_XP_BASE = 100


def level_for_xp(total_xp: int) -> int:
    return floor(sqrt(max(total_xp, 0) / LEVEL_XP_BASE)) + 1


def _monday_of(day: date) -> date:
    return day - timedelta(days=day.weekday())


class GamificationService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def award_card_review(self, user_id: str, dedup_key: str) -> int:
        amount = await self._coefficient(XpCoefficientKey.CARD_REVIEW)
        return await self._award(user_id, ACTION_CARD_REVIEW, dedup_key, amount)

    async def award_chat_message(self, user_id: str, dedup_key: str) -> int:
        user = (await self._session.execute(select(User).where(User.id == user_id).with_for_update())).scalars().first()
        if user is None:
            return 0
        amount = await self._coefficient(XpCoefficientKey.CHAT_MESSAGE)
        cap = await self._coefficient(XpCoefficientKey.CHAT_DAILY_CAP)
        day = today_msk()
        earned = await self._action_xp_on_day(user_id, ACTION_CHAT_MESSAGE, day)
        remaining = cap - earned
        if remaining <= 0:
            return 0
        award_amount = min(amount, remaining)
        return await self._award(user_id, ACTION_CHAT_MESSAGE, dedup_key, award_amount)

    async def award_story_read(self, user_id: str, story_id: str, size: str) -> int:
        coeff_key = STORY_SIZE_COEFFICIENTS.get(size)
        if coeff_key is None:
            return 0
        amount = await self._coefficient(coeff_key)
        return await self._award(user_id, ACTION_STORY_READ, story_id, amount)

    async def award_exercise_session(self, user_id: str, session_id: str) -> int:
        amount = await self._coefficient(XpCoefficientKey.EXERCISE_SESSION)
        return await self._award(user_id, ACTION_EXERCISE_SESSION, session_id, amount)

    async def set_daily_goal(self, user_id: str, goal: int | None) -> dict[str, Any] | None:
        user = (await self._session.execute(select(User).where(User.id == user_id).with_for_update())).scalars().first()
        if user is None:
            return None
        user.daily_xp_goal = goal
        await self._advance_streak(user, today_msk())
        await self._session.commit()
        await self._session.refresh(user)
        return await self._summary(user)

    async def get_summary(self, user_id: str) -> dict[str, Any] | None:
        user = (await self._session.execute(select(User).where(User.id == user_id).with_for_update())).scalars().first()
        if user is None:
            return None
        await self._advance_streak(user, today_msk())
        await self._session.commit()
        await self._session.refresh(user)
        return await self._summary(user)

    async def _award(
        self,
        user_id: str,
        action_type: str,
        dedup_key: str,
        amount: int,
    ) -> int:
        if amount <= 0:
            return 0
        existing = (
            (
                await self._session.execute(
                    select(XpEvent.id).where(
                        XpEvent.user_id == user_id,
                        XpEvent.action_type == action_type,
                        XpEvent.dedup_key == dedup_key,
                    )
                )
            )
            .scalars()
            .first()
        )
        if existing is not None:
            return 0
        user = (await self._session.execute(select(User).where(User.id == user_id).with_for_update())).scalars().first()
        if user is None:
            return 0
        day = today_msk()
        event = XpEvent(
            user_id=user_id,
            action_type=action_type,
            dedup_key=dedup_key,
            xp_amount=amount,
            msk_date=day,
        )
        self._session.add(event)
        await self._session.flush()
        user.total_xp = (user.total_xp or 0) + amount
        await self._advance_streak(user, day)
        await self._session.commit()
        return amount

    async def _coefficient(self, key: XpCoefficientKey) -> int:
        row = (await self._session.execute(select(XpCoefficient).where(XpCoefficient.key == key))).scalars().first()
        if row is None:
            return DEFAULT_COEFFICIENTS.get(key, 0)  # type: ignore[no-any-return]
        return row.value  # type: ignore[no-any-return]

    async def _action_xp_on_day(self, user_id: str, action_type: str, day: date) -> int:
        result = await self._session.execute(
            select(func.coalesce(func.sum(XpEvent.xp_amount), 0)).where(
                XpEvent.user_id == user_id,
                XpEvent.action_type == action_type,
                XpEvent.msk_date == day,
            )
        )
        return result.scalar() or 0

    async def _day_xp(self, user_id: str, day: date) -> int:
        result = await self._session.execute(
            select(func.coalesce(func.sum(XpEvent.xp_amount), 0)).where(
                XpEvent.user_id == user_id, XpEvent.msk_date == day
            )
        )
        return result.scalar() or 0

    async def _advance_streak(self, user: User, today: date) -> None:
        goal = user.daily_xp_goal
        week_start = _monday_of(today)
        if user.last_freeze_week_start is None or user.last_freeze_week_start < week_start:
            user.last_freeze_week_start = week_start
            if (user.freezes_available or 0) < 1:
                user.freezes_available = 1

        streak = user.current_streak or 0
        last = user.last_counted_msk_date
        day = last + timedelta(days=1) if last is not None else today
        while day <= today:
            counted = goal is not None and await self._day_xp(user.id, day) >= goal
            if counted:
                streak += 1
                last = day
                day += timedelta(days=1)
            elif day < today:
                if (user.freezes_available or 0) > 0:
                    user.freezes_available = (user.freezes_available or 0) - 1
                else:
                    streak = 0
                last = day
                day += timedelta(days=1)
            else:
                break
        user.current_streak = streak
        user.last_counted_msk_date = last

    async def _summary(self, user: User) -> dict[str, Any]:
        today = today_msk()
        goal = user.daily_xp_goal
        xp_today = await self._day_xp(user.id, today)
        return {
            "total_xp": user.total_xp or 0,
            "level": level_for_xp(user.total_xp or 0),
            "current_streak": user.current_streak or 0,
            "freezes_available": user.freezes_available or 0,
            "daily_goal": {
                "goal": goal,
                "xp_today": xp_today,
                "reached": goal is not None and xp_today >= goal,
                "msk_date": today.isoformat(),
            },
        }
