from datetime import date

import pytest
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.gamification.model import XpCoefficient, XpCoefficientKey
from ai_language_tutor.services.gamification.service import GamificationService


def _create_user(db_engine: Engine, user_id: str = "u1") -> None:
    with Session(db_engine) as session:
        session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
        session.commit()


def _set_coefficient(db_engine: Engine, key: str, value: int) -> None:
    with Session(db_engine) as session:
        row = session.query(XpCoefficient).filter(XpCoefficient.key == key).first()
        if row is None:
            session.add(XpCoefficient(key=key, value=value))
        else:
            row.value = value
        session.commit()


def test_award_card_review_adds_xp(db_engine: Engine) -> None:
    _create_user(db_engine)
    service = GamificationService(db_engine)

    assert service.award_card_review("u1", "c1") == 1
    summary = service.get_summary("u1")
    assert summary is not None
    assert summary["total_xp"] == 1
    assert summary["level"] == 1


def test_award_is_idempotent_by_dedup_key(db_engine: Engine) -> None:
    _create_user(db_engine)
    service = GamificationService(db_engine)

    assert service.award_card_review("u1", "c1") == 1
    assert service.award_card_review("u1", "c1") == 0

    summary = service.get_summary("u1")
    assert summary is not None
    assert summary["total_xp"] == 1


def test_coefficient_change_applies_to_future_awards(db_engine: Engine) -> None:
    _create_user(db_engine)
    service = GamificationService(db_engine)

    assert service.award_card_review("u1", "c1") == 1
    _set_coefficient(db_engine, XpCoefficientKey.CARD_REVIEW, 5)
    assert service.award_card_review("u1", "c2") == 5

    summary = service.get_summary("u1")
    assert summary is not None
    assert summary["total_xp"] == 6


def test_story_read_awards_by_size(db_engine: Engine) -> None:
    _create_user(db_engine)
    service = GamificationService(db_engine)

    assert service.award_story_read("u1", "s1", "small") == 15
    assert service.award_story_read("u1", "s2", "medium") == 25
    assert service.award_story_read("u1", "s3", "large") == 40
    assert service.award_story_read("u1", "s3", "large") == 0

    summary = service.get_summary("u1")
    assert summary is not None
    assert summary["total_xp"] == 80


def test_chat_message_daily_cap(db_engine: Engine) -> None:
    _create_user(db_engine)
    service = GamificationService(db_engine)

    awarded = [service.award_chat_message("u1", f"m{i}") for i in range(12)]

    assert sum(awarded) == 10
    summary = service.get_summary("u1")
    assert summary is not None
    assert summary["total_xp"] == 10


def test_set_daily_goal_and_reached(db_engine: Engine) -> None:
    _create_user(db_engine)
    service = GamificationService(db_engine)

    service.set_daily_goal("u1", 1)
    service.award_card_review("u1", "c1")

    summary = service.get_summary("u1")
    assert summary is not None
    assert summary["daily_goal"]["goal"] == 1
    assert summary["daily_goal"]["xp_today"] == 1
    assert summary["daily_goal"]["reached"] is True


def test_set_daily_goal_removal(db_engine: Engine) -> None:
    _create_user(db_engine)
    service = GamificationService(db_engine)

    service.set_daily_goal("u1", 10)
    service.set_daily_goal("u1", None)

    summary = service.get_summary("u1")
    assert summary is not None
    assert summary["daily_goal"]["goal"] is None
    assert summary["daily_goal"]["reached"] is False


def test_summary_for_missing_user_is_none(db_engine: Engine) -> None:
    service = GamificationService(db_engine)

    assert service.get_summary("missing") is None
    assert service.set_daily_goal("missing", 10) is None


def test_streak_grows_across_days(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    _create_user(db_engine)
    _set_coefficient(db_engine, XpCoefficientKey.CARD_REVIEW, 5)
    service = GamificationService(db_engine)
    service.set_daily_goal("u1", 5)

    monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 5))
    service.award_card_review("u1", "c1")
    assert service.get_summary("u1")["current_streak"] == 1

    monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 6))
    service.award_card_review("u1", "c2")
    assert service.get_summary("u1")["current_streak"] == 2


def test_freeze_preserves_streak_on_missed_day(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    _create_user(db_engine)
    _set_coefficient(db_engine, XpCoefficientKey.CARD_REVIEW, 5)
    service = GamificationService(db_engine)
    service.set_daily_goal("u1", 5)

    monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 5))
    service.award_card_review("u1", "c1")

    monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 7))
    service.award_card_review("u1", "c2")

    summary = service.get_summary("u1")
    assert summary["current_streak"] == 2
    assert summary["freezes_available"] == 0


def test_streak_resets_without_freeze(db_engine: Engine, monkeypatch: pytest.MonkeyPatch) -> None:
    _create_user(db_engine)
    _set_coefficient(db_engine, XpCoefficientKey.CARD_REVIEW, 5)
    service = GamificationService(db_engine)
    service.set_daily_goal("u1", 5)

    monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 5))
    service.award_card_review("u1", "c1")

    monkeypatch.setattr("ai_language_tutor.services.gamification.service.today_msk", lambda: date(2026, 1, 8))
    service.award_card_review("u1", "c2")

    summary = service.get_summary("u1")
    assert summary["current_streak"] == 1
    assert summary["freezes_available"] == 0
