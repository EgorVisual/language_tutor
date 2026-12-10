from datetime import datetime, timezone
from dataclasses import dataclass

from sqlalchemy import JSON, Date, Column, String, Integer, DateTime, UniqueConstraint
from core.database import Base
from sqlalchemy.dialects.postgresql import JSONB


def _now() -> datetime:
    return datetime.now(timezone.utc)


_JSON_TYPE = JSON().with_variant(JSONB, "postgresql")

SENTENCE_GRADING_ENABLED_KEY = "sentence_grading_enabled"
SENTENCE_GRADING_DAILY_LIMIT_KEY = "sentence_grading_daily_limit"
SENTENCE_GRADING_SESSION_LIMIT_KEY = "sentence_grading_session_limit"

DEFAULT_SENTENCE_GRADING_ENABLED = True
DEFAULT_SENTENCE_GRADING_DAILY_LIMIT = 50
DEFAULT_SENTENCE_GRADING_SESSION_LIMIT = 25


@dataclass(frozen=True)
class AiEconomyConfig:
    sentence_grading_enabled: bool
    sentence_grading_daily_limit: int
    sentence_grading_session_limit: int


DEFAULT_AI_ECONOMY_CONFIG = AiEconomyConfig(
    sentence_grading_enabled=DEFAULT_SENTENCE_GRADING_ENABLED,
    sentence_grading_daily_limit=DEFAULT_SENTENCE_GRADING_DAILY_LIMIT,
    sentence_grading_session_limit=DEFAULT_SENTENCE_GRADING_SESSION_LIMIT,
)


class AiUsage(Base):
    __tablename__ = "ai_usage"
    __table_args__ = (UniqueConstraint("user_id", "date", name="uq_ai_usage_user_date"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, nullable=False, index=True)
    date = Column(Date, nullable=False)
    call_count = Column(Integer, nullable=False, default=0)


class LlmResponseCache(Base):
    __tablename__ = "llm_response_cache"

    cache_key = Column(String, primary_key=True)
    payload = Column(_JSON_TYPE, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)


class AiSetting(Base):
    __tablename__ = "ai_settings"

    key = Column(String, primary_key=True)
    value = Column(String, nullable=False)
