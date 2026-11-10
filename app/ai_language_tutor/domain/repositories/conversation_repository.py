from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE

from ..conversation import DEFAULT_CONVERSATION_LANGUAGE, Message, Conversation


class ConversationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        user_id: str,
        profile: str = DEFAULT_PROFILE,
        blur_enabled: bool = False,
        pronunciation_enabled: bool = True,
        language: str = DEFAULT_CONVERSATION_LANGUAGE,
        deck_id: int | None = None,
    ) -> Conversation:
        conv = Conversation(
            user_id=user_id,
            profile=profile,
            blur_enabled=blur_enabled,
            pronunciation_enabled=pronunciation_enabled,
            language=language,
            deck_id=deck_id,
        )
        self._session.add(conv)
        await self._session.commit()
        await self._session.refresh(conv)
        return conv

    async def fetch_all(self, user_id: str) -> list[Conversation]:
        result = await self._session.execute(
            select(Conversation).where(Conversation.user_id == user_id).order_by(Conversation.updated_at.desc())
        )
        return list(result.scalars().all())

    async def get_by_id(self, conv_id: str, user_id: str) -> Conversation | None:
        return (
            (
                await self._session.execute(
                    select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user_id)
                )
            )
            .scalars()
            .first()
        )

    async def get_messages(self, conv_id: str, user_id: str) -> list[Message]:
        conv = (
            (
                await self._session.execute(
                    select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user_id)
                )
            )
            .scalars()
            .first()
        )
        if conv is None:
            return []
        result = await self._session.execute(
            select(Message).where(Message.conversation_id == conv_id).order_by(Message.id)
        )
        return list(result.scalars().all())

    async def add_message(self, conv_id: str, role: str, content: str, user_id: str | None = None) -> Message | None:
        conv = (await self._session.execute(select(Conversation).where(Conversation.id == conv_id))).scalars().first()
        if conv is None:
            return None
        if user_id is not None and conv.user_id != user_id:
            return None
        msg = Message(conversation_id=conv_id, role=role, content=content)
        self._session.add(msg)
        conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        await self._session.commit()
        await self._session.refresh(msg)
        return msg

    async def update_title(self, conv_id: str, title: str, user_id: str) -> bool:
        conv = (
            (
                await self._session.execute(
                    select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user_id)
                )
            )
            .scalars()
            .first()
        )
        if conv is None:
            return False
        conv.title = title  # type: ignore[assignment]
        conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        await self._session.commit()
        return True

    async def update_settings(
        self,
        conv_id: str,
        user_id: str,
        blur_enabled: bool | None = None,
        pronunciation_enabled: bool | None = None,
    ) -> bool:
        conv = (
            (
                await self._session.execute(
                    select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user_id)
                )
            )
            .scalars()
            .first()
        )
        if conv is None:
            return False
        if blur_enabled is not None:
            conv.blur_enabled = blur_enabled  # type: ignore[assignment]
        if pronunciation_enabled is not None:
            conv.pronunciation_enabled = pronunciation_enabled  # type: ignore[assignment]
        conv.updated_at = datetime.now(timezone.utc)  # type: ignore[assignment]
        await self._session.commit()
        return True

    async def delete(self, conv_id: str, user_id: str) -> bool:
        conv = (
            (
                await self._session.execute(
                    select(Conversation).where(Conversation.id == conv_id, Conversation.user_id == user_id)
                )
            )
            .scalars()
            .first()
        )
        if conv is None:
            return False
        await self._session.delete(conv)
        await self._session.commit()
        return True
