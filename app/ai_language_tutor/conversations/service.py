from typing import Any, Optional

from ai_language_tutor.conversations.models import Message, Conversation
from ai_language_tutor.conversations.repository import ConversationRepository
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE


def _serialize_conversation(conversation: Conversation) -> dict[str, Any]:
    return {
        "id": conversation.id,
        "title": conversation.title,
        "profile": conversation.profile,
        "blur_enabled": conversation.blur_enabled,
        "pronunciation_enabled": conversation.pronunciation_enabled,
        "created_at": conversation.created_at.isoformat(),
        "updated_at": conversation.updated_at.isoformat(),
    }


def _serialize_message(message: Message) -> dict[str, Any]:
    return {
        "id": message.id,
        "conversation_id": message.conversation_id,
        "role": message.role,
        "content": message.content,
        "timestamp": message.timestamp.isoformat(),
    }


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
        return _serialize_conversation(conv)

    def list_conversations(self) -> list[dict[str, Any]]:
        return [_serialize_conversation(c) for c in self._repository.fetch_all()]

    def get_conversation(self, conversation_id: str) -> Optional[dict[str, Any]]:
        conv = self._repository.get_by_id(conversation_id)

        if conv is None:
            return None

        return _serialize_conversation(conv)

    def get_messages(self, conversation_id: str) -> list[dict[str, Any]]:
        return [_serialize_message(m) for m in self._repository.get_messages(conversation_id)]

    def delete_conversation(self, conversation_id: str) -> bool:
        return self._repository.delete(conversation_id)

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
        return conversation.id  # type: ignore[return-value]

    def save_exchange(self, conversation_id: str, user_content: str, assistant_content: str) -> None:
        conv = self._repository.get_by_id(conversation_id)

        if conv and not conv.title:
            title = user_content[:60].strip()
            self._repository.update_title(conversation_id, title)

        self._repository.add_message(conversation_id, "user", user_content)
        self._repository.add_message(conversation_id, "assistant", assistant_content)
