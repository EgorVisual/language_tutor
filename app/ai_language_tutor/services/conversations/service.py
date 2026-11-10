from typing import Any

from ai_language_tutor.languages.registry import DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.domain.conversation import DEFAULT_CONVERSATION_LANGUAGE
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.domain.repositories.conversation_repository import ConversationRepository
from ai_language_tutor.services.conversations.mappers.message_mapper import message_to_dict
from ai_language_tutor.services.conversations.utils.conversation_utils import truncate_title
from ai_language_tutor.services.conversations.mappers.conversation_mapper import conversation_to_dict


class ConversationDeckNotFoundError(Exception):
    pass


class ConversationService:
    def __init__(
        self,
        repository: ConversationRepository,
        deck_repository: DeckRepository | None = None,
        gamification_service: GamificationService | None = None,
    ) -> None:
        self._repository = repository
        self._deck_repository = deck_repository
        self._gamification_service = gamification_service

    async def create_conversation(
        self,
        user_id: str,
        profile: str = DEFAULT_PROFILE,
        blur_enabled: bool = False,
        pronunciation_enabled: bool = True,
        language: str = DEFAULT_LEARNING_LANGUAGE,
        deck_id: int | None = None,
    ) -> dict[str, Any]:
        if deck_id is not None:
            if self._deck_repository is None:
                raise ConversationDeckNotFoundError(deck_id)
            deck = await self._deck_repository.get_by_id(deck_id, user_id)
            if deck is None:
                raise ConversationDeckNotFoundError(deck_id)
            language = deck.language or language
        conv = await self._repository.create(
            user_id=user_id,
            profile=profile,
            blur_enabled=blur_enabled,
            pronunciation_enabled=pronunciation_enabled,
            language=language,
            deck_id=deck_id,
        )
        result: dict[str, Any] = conversation_to_dict(conv)
        return result

    async def list_conversations(self, user_id: str) -> list[dict[str, Any]]:
        return [conversation_to_dict(c) for c in await self._repository.fetch_all(user_id)]

    async def get_conversation(self, conversation_id: str, user_id: str) -> dict[str, Any] | None:
        conv = await self._repository.get_by_id(conversation_id, user_id)

        if conv is None:
            return None

        result: dict[str, Any] = conversation_to_dict(conv)
        return result

    async def get_messages(self, conversation_id: str, user_id: str) -> list[dict[str, Any]]:
        return [message_to_dict(m) for m in await self._repository.get_messages(conversation_id, user_id)]

    async def delete_conversation(self, conversation_id: str, user_id: str) -> bool:
        return await self._repository.delete(conversation_id, user_id)  # type: ignore[no-any-return]

    async def rename_conversation(self, conv_id: str, user_id: str, title: str) -> bool:
        return await self._repository.update_title(conv_id, title, user_id)  # type: ignore[no-any-return]

    async def update_settings(
        self,
        conv_id: str,
        user_id: str,
        blur_enabled: bool | None = None,
        pronunciation_enabled: bool | None = None,
    ) -> bool:
        return await self._repository.update_settings(conv_id, user_id, blur_enabled, pronunciation_enabled)  # type: ignore[no-any-return]

    async def ensure_conversation(
        self,
        conversation_id: str | None,
        user_id: str,
        language: str = DEFAULT_CONVERSATION_LANGUAGE,
        deck_id: int | None = None,
    ) -> str:
        if conversation_id:
            if await self._repository.get_by_id(conversation_id, user_id):
                return conversation_id

        conversation = await self._repository.create(user_id, language=language, deck_id=deck_id)
        return conversation.id  # type: ignore[no-any-return]

    async def save_exchange(
        self, conversation_id: str, user_id: str, user_content: str, assistant_content: str
    ) -> None:
        conv = await self._repository.get_by_id(conversation_id, user_id)

        if conv and not conv.title:
            title = truncate_title(user_content)
            await self._repository.update_title(conversation_id, title, user_id)

        user_message = await self._repository.add_message(conversation_id, "user", user_content, user_id)
        await self._repository.add_message(conversation_id, "assistant", assistant_content, user_id)

        if user_message is not None:
            if self._gamification_service is None:
                raise RuntimeError("gamification_service is not configured")
            await self._gamification_service.award_chat_message(user_id, str(user_message.id))
