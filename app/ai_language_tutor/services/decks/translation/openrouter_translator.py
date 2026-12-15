import hashlib

from core.cache import Cache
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
    def __init__(self, model: str | None = None, cache: Cache | None = None) -> None:
        self._model = model or (SETTINGS.OPENROUTER.DEFAULT_MODEL or "openrouter/free")
        self._cache = cache

    async def translate_batch(
        self,
        words: list[tuple[str, str]],
        source_language: str = DEFAULT_LEARNING_LANGUAGE,
        target_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> list[TranslatedWord]:
        if not words:
            return []

        cached: dict[str, str] = {}
        uncached_words: list[tuple[str, str]] = []
        for front, back in words:
            value = await self._cached_translation(front, source_language, target_language)
            if value is not None:
                cached[front] = value
            else:
                uncached_words.append((front, back))

        fresh: dict[str, str] = {}
        if uncached_words:
            translated = await self._translate_uncached(uncached_words, source_language, target_language)
            for item in translated:
                await self._store_translation(item.word, source_language, target_language, item.translation)
                fresh[item.word] = item.translation

        result: list[TranslatedWord] = []
        for front, _back in words:
            translation = cached.get(front)
            if translation is None:
                translation = fresh.get(front)
            if translation is not None:
                result.append(TranslatedWord(word=front, translation=translation))
        return result

    async def _cached_translation(self, front: str, source_language: str, target_language: str) -> str | None:
        if self._cache is None:
            return None
        cached: str | None = await self._cache.get_text(self._translation_key(front, source_language, target_language))
        return cached

    async def _store_translation(
        self,
        front: str,
        source_language: str,
        target_language: str,
        translation: str,
    ) -> None:
        if self._cache is None:
            return
        await self._cache.set_text(
            self._translation_key(front, source_language, target_language),
            translation,
            SETTINGS.REDIS.TRANSLATION_TTL_SECONDS,
        )

    async def _translate_uncached(
        self,
        words: list[tuple[str, str]],
        source_language: str,
        target_language: str,
    ) -> list[TranslatedWord]:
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
        result: list[TranslatedWord] = []
        for item in items:
            translated = self._to_translated_word(item)
            if translated is not None:
                result.append(translated)
        return result

    def _translation_key(self, front: str, source_language: str, target_language: str) -> str:
        raw = f"{source_language}|{target_language}|{self._model}|{front}"
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return f"llm:translate:{digest}"

    def _to_translated_word(self, item: object) -> TranslatedWord | None:
        if not isinstance(item, dict):
            return None
        word = str(item.get("word", "")).strip()
        translation = str(item.get("translation", "")).strip()
        if not word or not translation:
            return None
        return TranslatedWord(word=word, translation=translation)
