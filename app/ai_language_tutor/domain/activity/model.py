from datetime import datetime, timezone

from sqlalchemy import JSON, Date, Index, Column, String, Integer, DateTime, ForeignKey
from core.database import Base
from sqlalchemy.dialects.postgresql import JSONB


EVENT_CARD_REVIEW = "card_review"
EVENT_STORY_READ = "story_read"


def _now() -> datetime:
    return datetime.now(timezone.utc)


_JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


class ActivityEvent(Base):
    __tablename__ = "activity_events"
    __table_args__ = (Index("ix_activity_events_user_event_msk", "user_id", "event_type", "msk_date"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String, nullable=False, index=True)
    entity_id = Column(String, nullable=False)
    payload = Column(_JSON_TYPE, nullable=False, default=dict)
    msk_date = Column(Date, nullable=False, index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
