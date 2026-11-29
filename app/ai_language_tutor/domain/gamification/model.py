from enum import StrEnum
from datetime import datetime, timezone

from sqlalchemy import Date, Column, String, Integer, DateTime, ForeignKey, UniqueConstraint
from core.database import Base


ACTION_CARD_REVIEW = "card_review"
ACTION_CHAT_MESSAGE = "chat_message"
ACTION_STORY_READ = "story_read"
ACTION_EXERCISE_SESSION = "exercise_session"


class XpCoefficientKey(StrEnum):
    CARD_REVIEW = "card_review_xp"
    CHAT_MESSAGE = "chat_message_xp"
    CHAT_DAILY_CAP = "chat_daily_cap"
    STORY_SMALL = "story_small_xp"
    STORY_MEDIUM = "story_medium_xp"
    STORY_LARGE = "story_large_xp"
    EXERCISE_SESSION = "exercise_session_xp"


DEFAULT_COEFFICIENTS: dict[XpCoefficientKey, int] = {
    XpCoefficientKey.CARD_REVIEW: 1,
    XpCoefficientKey.CHAT_MESSAGE: 1,
    XpCoefficientKey.CHAT_DAILY_CAP: 10,
    XpCoefficientKey.STORY_SMALL: 15,
    XpCoefficientKey.STORY_MEDIUM: 25,
    XpCoefficientKey.STORY_LARGE: 40,
    XpCoefficientKey.EXERCISE_SESSION: 5,
}

STORY_SIZE_COEFFICIENTS: dict[str, XpCoefficientKey] = {
    "small": XpCoefficientKey.STORY_SMALL,
    "medium": XpCoefficientKey.STORY_MEDIUM,
    "large": XpCoefficientKey.STORY_LARGE,
}


def _now() -> datetime:
    return datetime.now(timezone.utc)


class XpEvent(Base):
    __tablename__ = "xp_events"
    __table_args__ = (UniqueConstraint("user_id", "action_type", "dedup_key", name="uq_xp_events_user_action_dedup"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String, nullable=False, index=True)
    dedup_key = Column(String, nullable=False)
    xp_amount = Column(Integer, nullable=False)
    msk_date = Column(Date, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class XpCoefficient(Base):
    __tablename__ = "xp_coefficients"

    key = Column(String, primary_key=True)
    value = Column(Integer, nullable=False, default=1)
