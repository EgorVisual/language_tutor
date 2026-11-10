from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.gamification.model import XpCoefficient, XpCoefficientKey
from ai_language_tutor.services.gamification.service import GamificationService


async def _create_user(session: AsyncSession, user_id: str = "u1") -> None:
    session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
    await session.commit()


async def _set_coefficient(session: AsyncSession, key: str, value: int) -> None:
    row = (await session.execute(select(XpCoefficient).where(XpCoefficient.key == key))).scalars().first()
    if row is None:
        session.add(XpCoefficient(key=key, value=value))
    else:
        row.value = value
    await session.commit()


async def test_award_card_review_adds_xp(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        service = GamificationService(session)

        assert await service.award_card_review("u1", "c1") == 1
        summary = await service.get_summary("u1")
        assert summary is not None
        assert summary["total_xp"] == 1
        assert summary["level"] == 1


async def test_award_is_idempotent_by_dedup_key(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        service = GamificationService(session)

        assert await service.award_card_review("u1", "c1") == 1
        assert await service.award_card_review("u1", "c1") == 0

        summary = await service.get_summary("u1")
        assert summary is not None
        assert summary["total_xp"] == 1


async def test_coefficient_change_applies_to_future_awards(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        service = GamificationService(session)

        assert await service.award_card_review("u1", "c1") == 1
        await _set_coefficient(session, XpCoefficientKey.CARD_REVIEW, 5)
        assert await service.award_card_review("u1", "c2") == 5

        summary = await service.get_summary("u1")
        assert summary is not None
        assert summary["total_xp"] == 6


async def test_story_read_awards_by_size(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        service = GamificationService(session)

        assert await service.award_story_read("u1", "s1", "small") == 15
        assert await service.award_story_read("u1", "s2", "medium") == 25
        assert await service.award_story_read("u1", "s3", "large") == 40
        assert await service.award_story_read("u1", "s3", "large") == 0

        summary = await service.get_summary("u1")
        assert summary is not None
        assert summary["total_xp"] == 80


async def test_chat_message_daily_cap(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        service = GamificationService(session)

        awarded = [await service.award_chat_message("u1", f"m{i}") for i in range(12)]

        assert sum(awarded) == 10
        summary = await service.get_summary("u1")
        assert summary is not None
        assert summary["total_xp"] == 10


async def test_set_daily_goal_and_reached(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        service = GamificationService(session)

        await service.set_daily_goal("u1", 1)
        await service.award_card_review("u1", "c1")

        summary = await service.get_summary("u1")
        assert summary is not None
        assert summary["daily_goal"]["goal"] == 1
        assert summary["daily_goal"]["xp_today"] == 1
        assert summary["daily_goal"]["reached"] is True


async def test_set_daily_goal_removal(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        await _create_user(session)
        service = GamificationService(session)

        await service.set_daily_goal("u1", 10)
        await service.set_daily_goal("u1", None)

        summary = await service.get_summary("u1")
        assert summary is not None
        assert summary["daily_goal"]["goal"] is None
        assert summary["daily_goal"]["reached"] is False


async def test_summary_for_missing_user_is_none(session_maker: async_sessionmaker[AsyncSession]) -> None:
    async with session_maker() as session:
        service = GamificationService(session)

        assert await service.get_summary("missing") is None
        assert await service.set_daily_goal("missing", 10) is None


async def test_streak_grows_across_days(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        await _set_coefficient(session, XpCoefficientKey.CARD_REVIEW, 5)
        service = GamificationService(session)
        await service.set_daily_goal("u1", 5)

        monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 5))
        await service.award_card_review("u1", "c1")
        assert (await service.get_summary("u1"))["current_streak"] == 1

        monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 6))
        await service.award_card_review("u1", "c2")
        assert (await service.get_summary("u1"))["current_streak"] == 2


async def test_freeze_preserves_streak_on_missed_day(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        await _set_coefficient(session, XpCoefficientKey.CARD_REVIEW, 5)
        service = GamificationService(session)
        await service.set_daily_goal("u1", 5)

        monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 5))
        await service.award_card_review("u1", "c1")

        monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 7))
        await service.award_card_review("u1", "c2")

        summary = await service.get_summary("u1")
        assert summary["current_streak"] == 2
        assert summary["freezes_available"] == 0


async def test_streak_resets_without_freeze(
    session_maker: async_sessionmaker[AsyncSession], monkeypatch: pytest.MonkeyPatch
) -> None:
    async with session_maker() as session:
        await _create_user(session)
        await _set_coefficient(session, XpCoefficientKey.CARD_REVIEW, 5)
        service = GamificationService(session)
        await service.set_daily_goal("u1", 5)

        monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 5))
        await service.award_card_review("u1", "c1")

        monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 8))
        await service.award_card_review("u1", "c2")

        summary = await service.get_summary("u1")
        assert summary["current_streak"] == 1
        assert summary["freezes_available"] == 0
