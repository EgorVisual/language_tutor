from datetime import datetime, timezone

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey
from core.database import Base
from sqlalchemy.orm import relationship


DEFAULT_DECK_NAME = "General"
DEFAULT_DECK_LANGUAGE = "en"


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Deck(Base):
    __tablename__ = "decks"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String, nullable=False)
    language = Column(String, nullable=False, default=DEFAULT_DECK_LANGUAGE)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)
    daily_goal = Column(Integer, nullable=True)

    cards = relationship(
        "Card", back_populates="deck", cascade="all, delete-orphan"
    )
