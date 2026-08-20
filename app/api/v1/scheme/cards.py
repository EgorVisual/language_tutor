from typing import Optional

from pydantic import Field, BaseModel
from ai_language_tutor.services.cards.utils.scheduler import Grade


class CreateCardRequest(BaseModel):
    front: str = Field(min_length=1, max_length=200)
    back: str = Field(min_length=1)
    deck_id: Optional[int] = None
    example: Optional[str] = None


class ReviewCardRequest(BaseModel):
    grade: Grade