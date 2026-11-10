from core.config import SETTINGS
from core.log_config import logger
from core.openrouter import openrouter_client
from ai_language_tutor.chat_generator import ChatGenerator
from openai.types.chat.chat_completion import ChatCompletion
from ai_language_tutor.chat_generator.openrouter_chat_generator.schemes import OpenRouterChatPayload


class OpenRouterChatGenerator(ChatGenerator):
    def __init__(self) -> None:
        self.__api_key = SETTINGS.OPENROUTER.API_KEY

        self.__logger = logger

    async def generate_dialogue(self, chat_payload: OpenRouterChatPayload) -> ChatCompletion | None:
        try:
            completion = await openrouter_client.chat.completions.create(
                model=chat_payload.model_name,
                messages=chat_payload.messages,
                stream=chat_payload.streaming,
            )

            return completion  # type: ignore[no-any-return]
        except Exception as _:
            answer = "Сервис OpenRouter сейчас недоступен, обратитесь с запросом позднее"
            self.__logger.exception(answer)
            return None
