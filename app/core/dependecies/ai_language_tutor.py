from ai_language_tutor import AILanguageTutor
from ai_language_tutor.chat_generator.openrouter_chat_generator import OpenRouterChatGenerator


def get_ai_language_tutor() -> AILanguageTutor:
    return AILanguageTutor(
        chat_generator=OpenRouterChatGenerator(),
    )
