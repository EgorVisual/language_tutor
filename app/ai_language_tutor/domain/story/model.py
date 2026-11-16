from enum import StrEnum
import uuid
from datetime import datetime, timezone
from dataclasses import dataclass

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

STORY_SIZES: tuple[str, str, str] = ("small", "medium", "large")

DEFAULT_VALIDATION_ATTEMPTS = 2
DEFAULT_STORY_TEMPERATURE = 0.9

DEFAULT_WORD_QUOTAS: dict[str, int] = {
    "small": 5,
    "medium": 10,
    "large": 15,
}

DEFAULT_SIZE_SPECS: dict[str, tuple[int, int, int, int]] = {
    "small": (150, 200, 10, 15),
    "medium": (350, 400, 25, 30),
    "large": (700, 800, 45, 55),
}

SIZE_SPEC_FIELDS: tuple[str, str, str, str] = ("min_words", "max_words", "sentences_min", "sentences_max")

VALIDATION_ATTEMPTS_KEY = "validation_attempts"
TEMPERATURE_KEY = "temperature"


def word_quota_key(size: str) -> str:
    return f"word_quota_{size}"


def size_spec_key(size: str, field: str) -> str:
    return f"size_{field}_{size}"


@dataclass(frozen=True)
class StoryGenerationConfig:
    validation_attempts: int
    temperature: float
    word_quotas: dict[str, int]
    size_specs: dict[str, tuple[int, int, int, int]]


DEFAULT_STORY_GENERATION_CONFIG = StoryGenerationConfig(
    validation_attempts=DEFAULT_VALIDATION_ATTEMPTS,
    temperature=DEFAULT_STORY_TEMPERATURE,
    word_quotas=dict(DEFAULT_WORD_QUOTAS),
    size_specs=dict(DEFAULT_SIZE_SPECS),
)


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


class StoryGenerationSettings(Base):
    __tablename__ = "story_generation_settings"

    key = Column(String, primary_key=True)
    value = Column(String, nullable=False)
