from typing import Optional

from pydantic import Field, BaseModel
from ai_language_tutor.services.cards.utils.scheduler import Grade


class CardDTO(BaseModel):
    id: int
    front: str
    back: str
    example: Optional[str]
    deck_id: Optional[int]
    ease_factor: float
    interval_minutes: int
    repetitions: int
    due_at: str
    created_at: str
    learning: bool


class NewWordItem(BaseModel):
    word: str = Field(min_length=1)
    meaning: str = Field(min_length=1)


class CreateCardCommand(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    back: str = Field(min_length=1)
    deck_id: int
    example: Optional[str] = None


class UpdateCardCommand(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    back: str = Field(min_length=1)
    example: Optional[str] = None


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
