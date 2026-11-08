import uuid
from datetime import datetime, timezone

from sqlalchemy import Date, Column, String, Boolean, Integer, DateTime
from core.database import Base
from sqlalchemy.orm import relationship


DEFAULT_SUPPORT_LANGUAGE = "ru"
DEFAULT_DAILY_XP_GOAL = 20


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class User(Base):
    __tablename__ = "users"

    id = Column(String, primary_key=True, default=_uuid)
    email = Column(String, nullable=False, unique=True, index=True)
    password_hash = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    is_active = Column(Boolean, nullable=False, default=True)
    is_admin = Column(Boolean, nullable=False, default=False)
    support_language = Column(String, nullable=False, default=DEFAULT_SUPPORT_LANGUAGE)
    total_xp = Column(Integer, nullable=False, default=0)
    current_streak = Column(Integer, nullable=False, default=0)
    freezes_available = Column(Integer, nullable=False, default=0)
    daily_xp_goal = Column(Integer, nullable=True, default=DEFAULT_DAILY_XP_GOAL)
    last_counted_msk_date = Column(Date, nullable=True)
    last_freeze_week_start = Column(Date, nullable=True)

    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
