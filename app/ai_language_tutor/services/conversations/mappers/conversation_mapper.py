from typing import Any

from ai_language_tutor.domain.models.conversation import Conversation


class ConversationMapper:
    @staticmethod
    def to_dict(conversation: Conversation) -> dict[str, Any]:
        return {
            "id": conversation.id,
            "title": conversation.title,
            "profile": conversation.profile,
            "language": conversation.language,
            "deck_id": conversation.deck_id,
            "blur_enabled": conversation.blur_enabled,
            "pronunciation_enabled": conversation.pronunciation_enabled,
            "created_at": conversation.created_at.isoformat(),
            "updated_at": conversation.updated_at.isoformat(),
        }


conversation_to_dict = ConversationMapper.to_dict
