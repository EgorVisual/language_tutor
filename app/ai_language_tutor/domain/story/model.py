from enum import StrEnum
import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Column, String, Integer, DateTime, ForeignKey
from core.database import Base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


_JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class StoryStatus(StrEnum):
    NEW = "new"
    PASSED = "passed"
    LEARNING = "learning"


DEFAULT_QUIZ_QUESTION_COUNTS: dict[str, int] = {
    "small": 5,
    "medium": 10,
    "large": 15,
}


class Story(Base):
    __tablename__ = "stories"

    id = Column(String, primary_key=True, default=_uuid)
    deck_id = Column(Integer, ForeignKey("decks.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String, nullable=False)
    size = Column(String, nullable=False)
    level = Column(Integer, nullable=False)
    language = Column(String, nullable=False, default="en")
    translation_language = Column(String, nullable=False, default="ru")
    genre = Column(String, nullable=True)
    genre_custom = Column(String, nullable=True)
    preset_id = Column(Integer, ForeignKey("story_presets.id", ondelete="SET NULL"), nullable=True)
    sentences = Column(_JSON_TYPE, nullable=False, default=list)
    target_words = Column(_JSON_TYPE, nullable=False, default=list)
    questions = Column(_JSON_TYPE, nullable=False, default=list)
    status = Column(String, nullable=True, default=StoryStatus.NEW.value)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)

    deck = relationship("Deck")


class StoryQuizQuestionCount(Base):
    __tablename__ = "story_quiz_question_count"

    size = Column(String, primary_key=True)
    value = Column(Integer, nullable=False, default=1)
