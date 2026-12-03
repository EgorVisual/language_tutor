from pydantic import Field, BaseModel, model_validator
from ai_language_tutor.services.cards.utils.scheduler import Grade


class CreateCardRequest(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    back: str = Field(default="", max_length=1000)
    deck_id: int | None = None
    translation: str | None = None
    example: str | None = None
    transcription: str | None = None
    part_of_speech: str | None = Field(default=None, max_length=50)
    is_draft: bool = False

    @model_validator(mode="after")
    def require_back_for_ready_card(self) -> "CreateCardRequest":
        if not self.is_draft and not self.back.strip():
            raise ValueError("back is required for a ready card")
        return self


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
