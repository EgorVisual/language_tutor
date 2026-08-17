from typing import Optional
from datetime import datetime, timezone

from sqlalchemy import text
from core.database import Base, engine
from sqlalchemy.orm import Session
from ai_language_tutor.conversations.models import Message, Conversation
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE


class ConversationRepository:
    def __init__(self) -> None:
        Base.metadata.create_all(bind=engine)
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE conversations ADD COLUMN IF NOT EXISTS "
                "profile VARCHAR DEFAULT '" + DEFAULT_PROFILE + "' NOT NULL"
            ))
            conn.execute(text(
                "ALTER TABLE conversations ADD COLUMN IF NOT EXISTS "
                "blur_enabled BOOLEAN DEFAULT FALSE NOT NULL"
            ))
            conn.execute(text(
                "ALTER TABLE conversations ADD COLUMN IF NOT EXISTS "
                "pronunciation_enabled BOOLEAN DEFAULT TRUE NOT NULL"
            ))
            conn.commit()

    def create(
        self,
        profile: str = DEFAULT_PROFILE,
        blur_enabled: bool = False,
        pronunciation_enabled: bool = True,
    ) -> Conversation:
        with Session(engine) as session:
            conv = Conversation(
                profile=profile,
                blur_enabled=blur_enabled,
                pronunciation_enabled=pronunciation_enabled,
            )
            session.add(conv)
            session.commit()
            session.refresh(conv)
            return conv

    def fetch_all(self) -> list[Conversation]:
        with Session(engine) as session:
            return (
                session.query(Conversation)
                .order_by(Conversation.updated_at.desc())
                .all()
            )

    def get_by_id(self, conv_id: str) -> Optional[Conversation]:
        with Session(engine) as session:
            return session.query(Conversation).filter(Conversation.id == conv_id).first()

    def get_messages(self, conv_id: str) -> list[Message]:
        with Session(engine) as session:
            return (
                session.query(Message)
                .filter(Message.conversation_id == conv_id)
                .order_by(Message.id)
                .all()
            )

    def add_message(self, conv_id: str, role: str, content: str) -> Message:
        with Session(engine) as session:
            msg = Message(conversation_id=conv_id, role=role, content=content)
            session.add(msg)
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv:
                conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
            session.commit()
            session.refresh(msg)
            return msg

    def update_title(self, conv_id: str, title: str) -> None:
        with Session(engine) as session:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv:
                conv.title = title  # type: ignore[assignment]
                conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
                session.commit()

    def update_settings(
        self,
        conv_id: str,
        blur_enabled: Optional[bool] = None,
        pronunciation_enabled: Optional[bool] = None,
    ) -> bool:
        with Session(engine) as session:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv is None:
                return False
            if blur_enabled is not None:
                conv.blur_enabled = blur_enabled
            if pronunciation_enabled is not None:
                conv.pronunciation_enabled = pronunciation_enabled
            conv.updated_at = datetime.now(timezone.utc)
            session.commit()
            return True

    def delete(self, conv_id: str) -> bool:
        with Session(engine) as session:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv is None:
                return False
            session.delete(conv)
            session.commit()
            return True
