from typing import Any

from ai_language_tutor.domain.models.conversation import Message


class MessageMapper:
    @staticmethod
    def to_dict(message: Message) -> dict[str, Any]:
        return {
            "id": message.id,
            "conversation_id": message.conversation_id,
            "role": message.role,
            "content": message.content,
            "timestamp": message.timestamp.isoformat(),
        }


message_to_dict = MessageMapper.to_dict
