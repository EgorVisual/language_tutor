import uuid
from datetime import datetime, timezone

from sqlalchemy import Text, Column, String, Boolean, Integer, DateTime, BigInteger, ForeignKey
from core.database import Base
from sqlalchemy.orm import relationship
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE


DEFAULT_CONVERSATION_LANGUAGE = "en"


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _uuid() -> str:
    return str(uuid.uuid4())


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(String, primary_key=True, default=_uuid)
    user_id = Column(String, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    title = Column(String, nullable=False, default="")
    profile = Column(String, nullable=False, default=DEFAULT_PROFILE)
    language = Column(String, nullable=False, default=DEFAULT_CONVERSATION_LANGUAGE)
    deck_id = Column(BigInteger, ForeignKey("decks.id", ondelete="SET NULL"), nullable=True, index=True)
    blur_enabled = Column(Boolean, nullable=False, default=False)
    pronunciation_enabled = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)

    messages = relationship(
        "Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.id"
    )
    deck = relationship("Deck")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    conversation_id = Column(String, ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=_now)

    conversation = relationship("Conversation", back_populates="messages")
