from pydantic import Field, BaseModel
from ai_language_tutor.services.cards.utils.scheduler import Grade


class CreateCardRequest(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    back: str = Field(min_length=1)
    deck_id: int | None = None
    translation: str | None = None
    example: str | None = None
    transcription: str | None = None
    difficulty: int | None = Field(default=None, ge=1, le=10)
    part_of_speech: str | None = Field(default=None, max_length=50)


class CreateCardFromSelectionRequest(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    value: str = Field(min_length=1, max_length=1000)
    translation: str | None = Field(default=None, max_length=1000)
    sentence: str | None = Field(default=None, max_length=1000)
    deck_id: int


class ReviewCardRequest(BaseModel):
    grade: Grade


class TranslateCardResponse(BaseModel):
    translation: str
