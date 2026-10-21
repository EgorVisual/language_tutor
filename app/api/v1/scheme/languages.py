from pydantic import Field, BaseModel


class LanguageItem(BaseModel):
    code: str
    name_en: str
    name_native: str
    flag: str
    tts_tag: str
    stt_code: str | None = None


class LanguageListResponse(BaseModel):
    languages: list[LanguageItem]
    default_learning_language: str
    default_support_language: str


class LanguageUiResponse(BaseModel):
    code: str
    strings: dict[str, str] = Field(default_factory=dict)
    plurals: dict[str, dict[str, str]] = Field(default_factory=dict)
