from math import sqrt, floor
from typing import Any
from datetime import date, timedelta

from sqlalchemy import func
from core.database import engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from core.time_utils import today_msk
from sqlalchemy.engine import Engine
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.gamification.model import (
    ACTION_STORY_READ,
    ACTION_CARD_REVIEW,
    ACTION_CHAT_MESSAGE,
    DEFAULT_COEFFICIENTS,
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


def _is_unique_violation(exc: IntegrityError) -> bool:
    orig = getattr(exc, "orig", None)
    if orig is None:
        return False
    sqlstate = getattr(orig, "sqlstate", None)
    if sqlstate == "23505":
        return True
    diag = getattr(orig, "diag", None)
    if diag is not None and diag.constraint_name == "uq_xp_events_user_action_dedup":
        return True
    return "UNIQUE constraint failed" in str(orig)


class GamificationService:
    def __init__(self, db_engine: Engine | None = None) -> None:
        self._engine = db_engine or engine

    def award_card_review(self, user_id: str, dedup_key: str) -> int:
        with Session(self._engine) as session:
            amount = self._coefficient(session, XpCoefficientKey.CARD_REVIEW)
            return self._award(session, user_id, ACTION_CARD_REVIEW, dedup_key, amount)

    def award_chat_message(self, user_id: str, dedup_key: str) -> int:
        with Session(self._engine) as session:
            user = session.query(User).filter(User.id == user_id).with_for_update().first()
            if user is None:
                return 0
            amount = self._coefficient(session, XpCoefficientKey.CHAT_MESSAGE)
            cap = self._coefficient(session, XpCoefficientKey.CHAT_DAILY_CAP)
            day = today_msk()
            earned = self._action_xp_on_day(session, user_id, ACTION_CHAT_MESSAGE, day)
            remaining = cap - earned
            if remaining <= 0:
                return 0
            award_amount = min(amount, remaining)
            return self._award(session, user_id, ACTION_CHAT_MESSAGE, dedup_key, award_amount)

    def award_story_read(self, user_id: str, story_id: str, size: str) -> int:
        coeff_key = STORY_SIZE_COEFFICIENTS.get(size)
        if coeff_key is None:
            return 0
        with Session(self._engine) as session:
            amount = self._coefficient(session, coeff_key)
            return self._award(session, user_id, ACTION_STORY_READ, story_id, amount)

    def set_daily_goal(self, user_id: str, goal: int | None) -> dict[str, Any] | None:
        with Session(self._engine) as session:
            user = session.query(User).filter(User.id == user_id).with_for_update().first()
            if user is None:
                return None
            user.daily_xp_goal = goal
            self._advance_streak(session, user, today_msk())
            session.commit()
            session.refresh(user)
            return self._summary(session, user)

    def get_summary(self, user_id: str) -> dict[str, Any] | None:
        with Session(self._engine) as session:
            user = session.query(User).filter(User.id == user_id).with_for_update().first()
            if user is None:
                return None
            self._advance_streak(session, user, today_msk())
            session.commit()
            session.refresh(user)
            return self._summary(session, user)

    def _award(
        self,
        session: Session,
        user_id: str,
        action_type: str,
        dedup_key: str,
        amount: int,
    ) -> int:
        if amount <= 0:
            return 0
        user = session.query(User).filter(User.id == user_id).with_for_update().first()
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
        session.add(event)
        try:
            session.flush()
        except IntegrityError as exc:
            session.rollback()
            if _is_unique_violation(exc):
                return 0
            raise
        user.total_xp = (user.total_xp or 0) + amount
        self._advance_streak(session, user, day)
        session.commit()
        return amount

    def _coefficient(self, session: Session, key: XpCoefficientKey) -> int:
        row = session.query(XpCoefficient).filter(XpCoefficient.key == key).first()
        if row is None:
            return DEFAULT_COEFFICIENTS.get(key, 0)  # type: ignore[no-any-return]
        return row.value  # type: ignore[no-any-return]

    def _action_xp_on_day(self, session: Session, user_id: str, action_type: str, day: date) -> int:
        return (
            session.query(func.coalesce(func.sum(XpEvent.xp_amount), 0))
            .filter(
                XpEvent.user_id == user_id,
                XpEvent.action_type == action_type,
                XpEvent.msk_date == day,
            )
            .scalar()
            or 0
        )

    def _day_xp(self, session: Session, user_id: str, day: date) -> int:
        return (
            session.query(func.coalesce(func.sum(XpEvent.xp_amount), 0))
            .filter(XpEvent.user_id == user_id, XpEvent.msk_date == day)
            .scalar()
            or 0
        )

    def _advance_streak(self, session: Session, user: User, today: date) -> None:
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
            counted = goal is not None and self._day_xp(session, user.id, day) >= goal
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

    def _summary(self, session: Session, user: User) -> dict[str, Any]:
        today = today_msk()
        goal = user.daily_xp_goal
        xp_today = self._day_xp(session, user.id, today)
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
