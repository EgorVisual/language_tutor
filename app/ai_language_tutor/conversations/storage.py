from typing import Any, Optional
from datetime import datetime, timezone

from core.database import Base, engine
from sqlalchemy.orm import Session

from .models import Message, Conversation


class ConversationStorage:
    def __init__(self) -> None:
        Base.metadata.create_all(bind=engine)

    def _serialize_conv(self, conv: Conversation) -> dict[str, Any]:
        return {
            "id": conv.id,
            "title": conv.title,
            "created_at": conv.created_at.isoformat(),
            "updated_at": conv.updated_at.isoformat(),
        }

    def _serialize_msg(self, msg: Message) -> dict[str, Any]:
        return {
            "id": msg.id,
            "conversation_id": msg.conversation_id,
            "role": msg.role,
            "content": msg.content,
            "timestamp": msg.timestamp.isoformat(),
        }

    def create_conversation(self) -> dict[str, Any]:
        with Session(engine) as session:
            conv = Conversation()
            session.add(conv)
            session.commit()
            session.refresh(conv)
            return self._serialize_conv(conv)

    def list_conversations(self) -> list[dict[str, Any]]:
        with Session(engine) as session:
            convs = (
                session.query(Conversation)
                .order_by(Conversation.updated_at.desc())
                .all()
            )
            return [self._serialize_conv(c) for c in convs]

    def get_conversation(self, conv_id: str) -> Optional[dict[str, Any]]:
        with Session(engine) as session:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv is None:
                return None
            return self._serialize_conv(conv)

    def get_messages(self, conv_id: str) -> list[dict[str, Any]]:
        with Session(engine) as session:
            msgs = (
                session.query(Message)
                .filter(Message.conversation_id == conv_id)
                .order_by(Message.id)
                .all()
            )
            return [self._serialize_msg(m) for m in msgs]

    def add_message(self, conv_id: str, role: str, content: str) -> dict[str, Any]:
        with Session(engine) as session:
            msg = Message(conversation_id=conv_id, role=role, content=content)
            session.add(msg)
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv:
                conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
            session.commit()
            session.refresh(msg)
            return self._serialize_msg(msg)

    def update_title(self, conv_id: str, title: str) -> None:
        with Session(engine) as session:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv:
                conv.title = title  # type: ignore[assignment]
                conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
                session.commit()

    def delete_conversation(self, conv_id: str) -> bool:
        with Session(engine) as session:
            conv = session.query(Conversation).filter(Conversation.id == conv_id).first()
            if conv is None:
                return False
            session.delete(conv)
            session.commit()
            return True
