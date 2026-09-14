from pydantic import BaseModel


class DeckDTO(BaseModel):
    id: int
    name: str
    card_count: int = 0
    due_count: int = 0
    avg_difficulty: float | None = None
    scored_count: int = 0
    unscored_count: int = 0
    created_at: str
    updated_at: str


class CreateDeckCommand(BaseModel):
    name: str
