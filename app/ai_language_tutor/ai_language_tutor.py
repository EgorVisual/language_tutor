from typing import Any

from ai_language_tutor.chat_generator import ChatGenerator
from ai_language_tutor.languages.registry import DEFAULT_SUPPORT_LANGUAGE, DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.chat_generator.schemes import ChatMessage, ChatPayload
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE, build_profile_prompt
from ai_language_tutor.chat_generator.openrouter_chat_generator.schemes import OpenRouterChatPayload


class AILanguageTutor:
    def __init__(self, chat_generator: ChatGenerator) -> None:
        self.__chat_generator = chat_generator

    def generate_answer(
        self, chat_payload: ChatPayload, prompt_text: str | None = None
    ) -> Any | None:
        payload = OpenRouterChatPayload(**chat_payload.model_dump())
        payload_with_prompt = self.__set_prompt(payload, prompt_text)
        answer = self.__chat_generator.generate_dialogue(payload_with_prompt)
        return answer

    def __set_prompt(
        self, payload: OpenRouterChatPayload, prompt_text: str | None = None
    ) -> OpenRouterChatPayload:
        content = prompt_text or build_profile_prompt(
            DEFAULT_PROFILE, DEFAULT_LEARNING_LANGUAGE, DEFAULT_SUPPORT_LANGUAGE
        )
        prompt_message = ChatMessage(role="system", content=content)
        payload.messages.insert(0, prompt_message)
        return payload
