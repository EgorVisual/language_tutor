from typing import Optional

from core.config import SETTINGS
from core.openai import openai_client
from core.log_config import logger
from ai_language_tutor.chat_generator import ChatGenerator
from ai_language_tutor.chat_generator.schemes import ChatMessage
from ai_language_tutor.chat_generator.openai_chat_generator.schemes import OpenAIChatPayload


class OpenAIChatGenerator(ChatGenerator):
    def __init__(self) -> None:
        self.__api_key = SETTINGS.OPEN_AI.API_KEY

        self.__logger = logger

    def generate_dialogue(self, chat_payload: OpenAIChatPayload) -> Optional[ChatMessage]:
        try:
            completion = openai_client.chat.completions.create(
                model=chat_payload.model_name,
                messages=chat_payload.messages,
                max_completion_tokens=chat_payload.max_tokens,
                temperature=chat_payload.temperature,
                top_p=chat_payload.top_p,
                frequency_penalty=chat_payload.frequency_penalty,
                presence_penalty=chat_payload.presence_penalty,
                timeout=300,
            )

            content: str = completion.choices[0].message.content
            role: str = completion.choices[0].message.role

            chat_message = ChatMessage(
                content=content,
                role=role,
            )

            return chat_message
        except Exception as _:
            answer = "Сервис openai сейчас недоступен, обратитесь с запросом позднее"
            self.__logger.exception(answer)
            return None
