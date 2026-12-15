from core.dependecies.cache import get_cache
from ai_language_tutor.services.decks.translation.translator import WordTranslator
from ai_language_tutor.services.decks.translation.openrouter_translator import OpenRouterWordTranslator


def get_word_translator() -> WordTranslator:
    return OpenRouterWordTranslator(cache=get_cache())
