from typing import Any, Optional

from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE
from ai_language_tutor.domain.repositories.conversation_repository import ConversationRepository

from ai_language_tutor.services.conversations.mappers.message_mapper import message_to_dict
from ai_language_tutor.services.conversations.utils.conversation_utils import truncate_title
from ai_language_tutor.services.conversations.mappers.conversation_mapper import conversation_to_dict


class ConversationService:
    def __init__(self, repository: ConversationRepository) -> None:
        self._repository = repository


    def create_conversation(
        self,
        profile: str = DEFAULT_PROFILE,
        blur_enabled: bool = False,
        pronunciation_enabled: bool = True,
    ) -> dict[str, Any]:
        conv = self._repository.create(profile, blur_enabled, pronunciation_enabled)
        return conversation_to_dict(conv)

    def list_conversations(self) -> list[dict[str, Any]]:
        return [conversation_to_dict(c) for c in self._repository.fetch_all()]

    def get_conversation(self, conversation_id: str) -> Optional[dict[str, Any]]:
        conv = self._repository.get_by_id(conversation_id)

        if conv is None:
            return None

        return conversation_to_dict(conv)

    def get_messages(self, conversation_id: str) -> list[dict[str, Any]]:
        return [message_to_dict(m) for m in self._repository.get_messages(conversation_id)]

    def delete_conversation(self, conversation_id: str) -> bool:
        return self._repository.delete(conversation_id)  # type: ignore[no-any-return]

    def rename_conversation(self, conv_id: str, title: str) -> None:
        self._repository.update_title(conv_id, title)

    def update_settings(
        self,
        conv_id: str,
        blur_enabled: Optional[bool] = None,
        pronunciation_enabled: Optional[bool] = None,
    ) -> bool:
        return self._repository.update_settings(conv_id, blur_enabled, pronunciation_enabled)  # type: ignore[no-any-return]

    def ensure_conversation(self, conversation_id: Optional[str]) -> str:
        if conversation_id and self._repository.get_by_id(conversation_id):
            return conversation_id

        conversation = self._repository.create()
        return conversation.id  # type: ignore[no-any-return]

    def save_exchange(self, conversation_id: str, user_content: str, assistant_content: str) -> None:
        conv = self._repository.get_by_id(conversation_id)

        if conv and not conv.title:
            title = truncate_title(user_content)
            self._repository.update_title(conversation_id, title)

        self._repository.add_message(conversation_id, "user", user_content)
        self._repository.add_message(conversation_id, "assistant", assistant_content)
