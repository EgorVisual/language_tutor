from abc import ABC, abstractmethod
from typing import Any, Optional

from ai_language_tutor.chat_generator.schemes import ChatPayload


class ChatGenerator(ABC):
    @abstractmethod
    def generate_dialogue(self, chat_payload: ChatPayload) -> Optional[Any]: ...
