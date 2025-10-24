from core.config import SETTINGS
from ai_language_tutor.chat_generator.schemes import ChatPayload


class OpenAIChatPayload(ChatPayload):
    streaming: bool
    max_tokens: int = SETTINGS.OPEN_AI.DEFAULT_MAX_TOKENS
    temperature: float = SETTINGS.OPEN_AI.DEFAULT_TEMPERATURE
    top_p: float = SETTINGS.OPEN_AI.DEFAULT_TOP_P
    frequency_penalty: float = SETTINGS.OPEN_AI.DEFAULT_FREQUENCY_PENALTY
    presence_penalty: float = SETTINGS.OPEN_AI.DEFAULT_PRESENCE_PENALTY
