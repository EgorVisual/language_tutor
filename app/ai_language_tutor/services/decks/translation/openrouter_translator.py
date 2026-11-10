from core.config import SETTINGS
from core.log_config import logger
from core.openrouter import openrouter_client
from ai_language_tutor.languages.registry import DEFAULT_SUPPORT_LANGUAGE, DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.services.decks.utils.llm_json import parse_json_array
from ai_language_tutor.services.decks.translation.prompt import build_translation_prompt
from ai_language_tutor.services.decks.translation.translator import (
    TranslatedWord,
    WordTranslator,
)


class OpenRouterWordTranslator(WordTranslator):
    def __init__(self, model: str | None = None) -> None:
        self._model = model or (SETTINGS.OPENROUTER.DEFAULT_MODEL or "openrouter/free")

    async def translate_batch(
        self,
        words: list[tuple[str, str]],
        source_language: str = DEFAULT_LEARNING_LANGUAGE,
        target_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> list[TranslatedWord]:
        if not words:
            return []
        prompt = build_translation_prompt(words, source_language, target_language)
        try:
            completion = await openrouter_client.chat.completions.create(
                model=self._model,
                messages=[
                    {"role": "system", "content": "You are a precise JSON-returning translator."},
                    {"role": "user", "content": prompt},
                ],
            )
        except Exception:  # noqa: BLE001
            logger.exception("Translation failed for batch of %d words", len(words))
            return []

        raw = completion.choices[0].message.content if completion.choices else None
        items = parse_json_array(raw or "")
        return [self._to_translated_word(item) for item in items if self._to_translated_word(item) is not None]

    def _to_translated_word(self, item: object) -> TranslatedWord | None:
        if not isinstance(item, dict):
            return None
        word = str(item.get("word", "")).strip()
        translation = str(item.get("translation", "")).strip()
        if not word or not translation:
            return None
        return TranslatedWord(word=word, translation=translation)
