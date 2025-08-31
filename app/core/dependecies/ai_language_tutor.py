from ai_language_tutor import AILanguageTutor
from ai_language_tutor.chat_generator.openai_chat_generator import OpenAIChatGenerator


def get_ai_language_tutor() -> AILanguageTutor:
    return AILanguageTutor(
        chat_generator=OpenAIChatGenerator(),
    )
