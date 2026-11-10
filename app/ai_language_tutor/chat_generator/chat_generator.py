from abc import ABC, abstractmethod
from typing import Any

from ai_language_tutor.chat_generator.schemes import ChatPayload


class ChatGenerator(ABC):
    @abstractmethod
    async def generate_dialogue(self, chat_payload: ChatPayload) -> Any | None: ...
