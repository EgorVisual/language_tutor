from typing import Optional
from datetime import datetime, timezone

from core.database import Base, engine
from sqlalchemy.orm import Session

from ai_language_tutor.conversations.models import Message, Conversation


class ConversationRepository:
    def __init__(self) -> None:
        Base.metadata.create_all(bind=engine)

    def create(self) -> Conversation:
        with Session(engine) as session:
            conv = Conversation()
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

    def delete(self, conv_id: str) -> bool:
        with Session(engine) as session:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv is None:
                return False
            session.delete(conv)
            session.commit()
            return True
