from typing import Literal

from pydantic import Field, BaseModel
from ai_language_tutor.languages.validation import OptionalLanguageCodeMixin


StorySize = Literal["small", "medium", "large"]


class GenerateStoryRequest(BaseModel):
    deck_id: int
    size: StorySize = "medium"
    level: int = Field(default=3, ge=1, le=5)


class StorySentence(BaseModel):
    text: str
    translation: str


class StoryResponse(BaseModel):
    id: str
    deck_id: int
    title: str
    size: str
    level: int
    language: str
    translation_language: str
    sentences: list[StorySentence]
    target_words: list[str]
    created_at: str


class StorySummary(BaseModel):
    id: str
    deck_id: int
    title: str
    size: str
    level: int
    language: str
    translation_language: str
    created_at: str


class TranslateRequest(OptionalLanguageCodeMixin):
    text: str = Field(min_length=1, max_length=1000)
    language: str | None = None


class TranslateResponse(BaseModel):
    translation: str


class SaveCardRequest(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    sentence: str | None = Field(default=None, max_length=1000)
