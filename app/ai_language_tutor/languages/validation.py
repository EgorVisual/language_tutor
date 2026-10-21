"""Валидация кодов языков для схем API."""

from pydantic import BaseModel, field_validator
from ai_language_tutor.languages.registry import is_registered


def ensure_known_language(code: str) -> str:
    """Возвращает код языка, если он зарегистрирован; иначе выбрасывает ValueError."""
    if not is_registered(code):
        raise ValueError(f"Unknown language code: '{code}'")
    return code


class LanguageCodeMixin(BaseModel):
    """Миксин для схем с обязательным кодом языка изучаемого материала."""

    @field_validator("language", check_fields=False)
    @classmethod
    def validate_language(cls, value: str) -> str:
        return ensure_known_language(value)


class OptionalLanguageCodeMixin(BaseModel):
    """Миксин для схем с необязательным кодом языка изучаемого материала."""

    @field_validator("language", check_fields=False)
    @classmethod
    def validate_language(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return ensure_known_language(value)
