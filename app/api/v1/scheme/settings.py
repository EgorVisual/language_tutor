from pydantic import Field, BaseModel, field_validator
from ai_language_tutor.languages.validation import ensure_known_language

from api.v1.scheme.languages import LanguageItem


class SettingsResponse(BaseModel):
    support_language: str
    available_languages: list[LanguageItem]


class UpdateSettingsRequest(BaseModel):
    support_language: str = Field(min_length=2, max_length=8)

    @field_validator("support_language")
    @classmethod
    def validate_support_language(cls, value: str) -> str:
        return ensure_known_language(value)  # type: ignore[no-any-return]
