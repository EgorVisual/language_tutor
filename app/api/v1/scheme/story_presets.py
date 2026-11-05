from pydantic import Field, BaseModel
from ai_language_tutor.languages.validation import LanguageCodeMixin


class StoryPresetCreateRequest(LanguageCodeMixin):
    name: str = Field(min_length=1, max_length=200)
    prompt: str = Field(min_length=1)
    language: str


class StoryPresetUpdateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    prompt: str = Field(min_length=1)


class StoryPresetResponse(BaseModel):
    id: int
    name: str
    prompt: str
    language: str
    is_system: bool
    user_id: str | None = None
    created_at: str
