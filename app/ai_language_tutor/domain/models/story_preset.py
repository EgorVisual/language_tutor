from datetime import datetime, timezone

from sqlalchemy import Text, Column, String, Boolean, Integer, DateTime, ForeignKey
from core.database import Base


def _now() -> datetime:
    return datetime.now(timezone.utc)


class StoryPreset(Base):
    __tablename__ = "story_presets"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, nullable=False)
    prompt = Column(Text, nullable=False)
    language = Column(String, nullable=False, index=True)
    is_system = Column(Boolean, nullable=False, default=False)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)
