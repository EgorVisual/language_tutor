from typing import Any, Optional

from ai_language_tutor.chat_generator import ChatGenerator
from ai_language_tutor.chat_generator.schemes import ChatMessage, ChatPayload
from ai_language_tutor.prompts.language_tutor import prompt
from ai_language_tutor.chat_generator.openrouter_chat_generator.schemes import OpenRouterChatPayload


class AILanguageTutor:
    def __init__(self, chat_generator: ChatGenerator) -> None:
        self.__chat_generator = chat_generator

    def generate_answer(self, chat_payload: ChatPayload) -> Optional[Any]:
        payload = OpenRouterChatPayload(**chat_payload.model_dump())
        payload_with_prompt = self.__set_prompt(payload)
        answer = self.__chat_generator.generate_dialogue(payload_with_prompt)
        return answer

    def __set_prompt(self, payload: OpenRouterChatPayload) -> OpenRouterChatPayload:
        prompt_message = ChatMessage(
            role="system",
            content=prompt,
        )
        payload.messages.insert(0, prompt_message)
        return payload
