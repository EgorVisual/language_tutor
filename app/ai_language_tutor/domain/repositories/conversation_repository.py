from datetime import datetime, timezone

from core.database import engine
from sqlalchemy.orm import Session
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE

from ..models.conversation import DEFAULT_CONVERSATION_LANGUAGE, Message, Conversation


class ConversationRepository:
    def create(
        self,
        user_id: str,
        profile: str = DEFAULT_PROFILE,
        blur_enabled: bool = False,
        pronunciation_enabled: bool = True,
        language: str = DEFAULT_CONVERSATION_LANGUAGE,
        deck_id: int | None = None,
    ) -> Conversation:
        with Session(engine) as session:
            conv = Conversation(
                user_id=user_id,
                profile=profile,
                blur_enabled=blur_enabled,
                pronunciation_enabled=pronunciation_enabled,
                language=language,
                deck_id=deck_id,
            )
            session.add(conv)
            session.commit()
            session.refresh(conv)
            return conv

    def fetch_all(self, user_id: str) -> list[Conversation]:
        with Session(engine) as session:
            return (
                session.query(Conversation)
                .filter(Conversation.user_id == user_id)
                .order_by(Conversation.updated_at.desc())
                .all()
            )

    def get_by_id(self, conv_id: str, user_id: str) -> Conversation | None:
        with Session(engine) as session:
            return (
                session.query(Conversation)
                .filter(Conversation.id == conv_id, Conversation.user_id == user_id)
                .first()
            )

    def get_messages(self, conv_id: str, user_id: str) -> list[Message]:
        with Session(engine) as session:
            conv = (
                session.query(Conversation)
                .filter(Conversation.id == conv_id, Conversation.user_id == user_id)
                .first()
            )
            if conv is None:
                return []
            return (
                session.query(Message)
                .filter(Message.conversation_id == conv_id)
                .order_by(Message.id)
                .all()
            )

    def add_message(self, conv_id: str, role: str, content: str, user_id: str | None = None) -> Message | None:
        with Session(engine) as session:
            conv = (
                session.query(Conversation)
                .filter(Conversation.id == conv_id)
                .first()
            )
            if conv is None:
                return None
            if user_id is not None and conv.user_id != user_id:
                return None
            msg = Message(conversation_id=conv_id, role=role, content=content)
            session.add(msg)
            conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
            session.commit()
            session.refresh(msg)
            return msg

    def update_title(self, conv_id: str, title: str, user_id: str) -> bool:
        with Session(engine) as session:
            conv = (
                session.query(Conversation)
                .filter(Conversation.id == conv_id, Conversation.user_id == user_id)
                .first()
            )
            if conv is None:
                return False
            conv.title = title  # type: ignore[assignment]
            conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
            session.commit()
            return True

    def update_settings(
        self,
        conv_id: str,
        user_id: str,
        blur_enabled: bool | None = None,
        pronunciation_enabled: bool | None = None,
    ) -> bool:
        with Session(engine) as session:
            conv = (
                session.query(Conversation)
                .filter(Conversation.id == conv_id, Conversation.user_id == user_id)
                .first()
            )
            if conv is None:
                return False
            if blur_enabled is not None:
                conv.blur_enabled = blur_enabled
            if pronunciation_enabled is not None:
                conv.pronunciation_enabled = pronunciation_enabled
            conv.updated_at = datetime.now(timezone.utc)
            session.commit()
            return True

    def delete(self, conv_id: str, user_id: str) -> bool:
        with Session(engine) as session:
            conv = (
                session.query(Conversation)
                .filter(Conversation.id == conv_id, Conversation.user_id == user_id)
                .first()
            )
            if conv is None:
                return False
            session.delete(conv)
            session.commit()
            return True
