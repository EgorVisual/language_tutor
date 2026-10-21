"""Чистые функции конвертации данных для миграции мультиязычной схемы.

Функции не зависят от БД и используются как в Alembic-ревизиях, так и в
слоях приложения, поэтому единообразно покрываются unit-тестами.
"""

from typing import Any
from collections.abc import Mapping, Iterable


DEFAULT_LEGACY_TRANSLATION_LANGUAGE = "ru"
LEGACY_TEXT_KEY = "en"
LEGACY_TRANSLATION_KEY = "ru"


def translation_to_translations(
    translation: str | None,
    language: str = DEFAULT_LEGACY_TRANSLATION_LANGUAGE,
) -> dict[str, str]:
    """Преобразует legacy-перевод в словарь переводов по языкам."""
    if translation is None:
        return {}
    return {language: translation}


def translations_to_legacy_translation(
    translations: Mapping[str, str] | None,
    language: str = DEFAULT_LEGACY_TRANSLATION_LANGUAGE,
) -> str | None:
    """Извлекает legacy-перевод из словаря переводов."""
    if not translations:
        return None
    value = translations.get(language)
    if value is None:
        return None
    return str(value)


def sentences_to_text_translation(sentences: Iterable[Any] | None) -> list[dict[str, str]]:
    """Конвертирует предложения из формата ``{"en": ..., "ru": ...}`` в ``{"text": ..., "translation": ...}``.

    Уже сконвертированные предложения сохраняются без изменений.
    """
    result: list[dict[str, str]] = []
    for item in sentences or []:
        if not isinstance(item, Mapping):
            continue
        if "text" in item or "translation" in item:
            result.append(
                {
                    "text": str(item.get("text", "") or ""),
                    "translation": str(item.get("translation", "") or ""),
                }
            )
            continue
        result.append(
            {
                "text": str(item.get(LEGACY_TEXT_KEY, "") or ""),
                "translation": str(item.get(LEGACY_TRANSLATION_KEY, "") or ""),
            }
        )
    return result


def sentences_to_legacy_sentences(sentences: Iterable[Any] | None) -> list[dict[str, str]]:
    """Конвертирует предложения из формата ``{"text": ..., "translation": ...}`` в ``{"en": ..., "ru": ...}``."""
    result: list[dict[str, str]] = []
    for item in sentences or []:
        if not isinstance(item, Mapping):
            continue
        if LEGACY_TEXT_KEY in item or LEGACY_TRANSLATION_KEY in item:
            result.append(
                {
                    LEGACY_TEXT_KEY: str(item.get(LEGACY_TEXT_KEY, "") or ""),
                    LEGACY_TRANSLATION_KEY: str(item.get(LEGACY_TRANSLATION_KEY, "") or ""),
                }
            )
            continue
        result.append(
            {
                LEGACY_TEXT_KEY: str(item.get("text", "") or ""),
                LEGACY_TRANSLATION_KEY: str(item.get("translation", "") or ""),
            }
        )
    return result
