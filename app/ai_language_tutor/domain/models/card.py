from datetime import datetime, timezone

from sqlalchemy import JSON, Date, Text, Float, Column, String, Integer, DateTime, ForeignKey
from core.database import Base
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import JSONB


INITIAL_EASE_FACTOR = 2.5

_JSON_TYPE = JSON().with_variant(JSONB, "postgresql")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Card(Base):
    __tablename__ = "cards"

    id = Column(Integer, primary_key=True, autoincrement=True)
    front = Column(String, nullable=False)
    back = Column(Text, nullable=False)
    translations = Column(_JSON_TYPE, nullable=False, default=dict)
    example = Column(Text, nullable=True)
    transcription = Column(String, nullable=True)
    part_of_speech = Column(String, nullable=True)
    difficulty = Column(Integer, nullable=True)
    deck_id = Column(Integer, ForeignKey("decks.id", ondelete="CASCADE"), nullable=True, index=True)
    ease_factor = Column(Float, nullable=False, default=INITIAL_EASE_FACTOR)
    interval_minutes = Column(Integer, nullable=False, default=0)
    repetitions = Column(Integer, nullable=False, default=0)
    review_count = Column(Integer, nullable=False, default=0)
    lapses = Column(Integer, nullable=False, default=0)
    due_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)
    daily_goal_counted_on = Column(Date, nullable=True)

    deck = relationship("Deck", back_populates="cards")
