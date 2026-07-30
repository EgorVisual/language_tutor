from typing import Optional

from pydantic import Field, BaseModel
from core.config import SETTINGS
from ai_language_tutor.chat_generator.schemes import ChatMessage


class TutorChatRequestPayload(BaseModel):
    model: str = Field(default=SETTINGS.OPENROUTER.DEFAULT_MODEL, description="Модель")
    streaming: bool = Field(default=False, description="Включить ли Streaming мод")
    messages: list[ChatMessage] = Field(default_factory=list, description="Список сообщений")
    conversation_id: Optional[str] = Field(default=None, description="ID диалога для сохранения истории")
