from typing import Optional

from core.config import SETTINGS
from core.openai import openai_client
from openai.types.chat.chat_completion import ChatCompletion

from core.log_config import logger
from ai_language_tutor.chat_generator import ChatGenerator
from ai_language_tutor.chat_generator.openai_chat_generator.schemes import OpenAIChatPayload


class OpenAIChatGenerator(ChatGenerator):
    def __init__(self) -> None:
        self.__api_key = SETTINGS.OPEN_AI.API_KEY

        self.__logger = logger

    def generate_dialogue(self, chat_payload: OpenAIChatPayload) -> Optional[ChatCompletion]:
        try:
            completion = openai_client.chat.completions.create(
                model=chat_payload.model_name,
                messages=chat_payload.messages,
                stream=chat_payload.streaming,
            )

            return completion
        except Exception as _:
            answer = "Сервис openai сейчас недоступен, обратитесь с запросом позднее"
            self.__logger.exception(answer)
            return None
