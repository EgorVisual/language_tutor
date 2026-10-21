
from pydantic import Field, BaseModel
from ai_language_tutor.services.cards.utils.scheduler import Grade
from ai_language_tutor.services.cards.utils.card_status import CardStatus


class CardDTO(BaseModel):
    id: int
    front: str
    back: str
    translation: str | None
    example: str | None
    transcription: str | None
    difficulty: int | None
    deck_id: int | None
    ease_factor: float
    interval_minutes: int
    repetitions: int
    due_at: str
    created_at: str
    status: CardStatus


class NewWordItem(BaseModel):
    word: str = Field(min_length=1)
    meaning: str = Field(min_length=1)


class CreateCardCommand(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    back: str = Field(min_length=1)
    deck_id: int
    translation: str | None = None
    example: str | None = None
    transcription: str | None = None


class UpdateCardCommand(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    back: str = Field(min_length=1)
    translation: str | None = None
    example: str | None = None
    transcription: str | None = None


class ReviewCardCommand(BaseModel):
    grade: Grade


class ReviewResultDTO(BaseModel):
    card_id: int
    grade: str
    interval_minutes: int
    due_at: str


class CardStatsDTO(BaseModel):
    total: int
    new: int
    learning: int
    due: int
