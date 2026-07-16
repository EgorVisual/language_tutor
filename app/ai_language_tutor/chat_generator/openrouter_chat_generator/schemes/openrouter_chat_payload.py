from core.config import SETTINGS
from ai_language_tutor.chat_generator.schemes import ChatPayload


class OpenRouterChatPayload(ChatPayload):
    streaming: bool
    max_tokens: int = SETTINGS.OPENROUTER.DEFAULT_MAX_TOKENS
    temperature: float = SETTINGS.OPENROUTER.DEFAULT_TEMPERATURE
    top_p: float = SETTINGS.OPENROUTER.DEFAULT_TOP_P
    frequency_penalty: float = SETTINGS.OPENROUTER.DEFAULT_FREQUENCY_PENALTY
    presence_penalty: float = SETTINGS.OPENROUTER.DEFAULT_PRESENCE_PENALTY
