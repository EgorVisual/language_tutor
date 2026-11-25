from pydantic import BaseModel


class DeckDTO(BaseModel):
    id: int
    name: str
    card_count: int = 0
    due_count: int = 0
    untranslated_count: int = 0
    created_at: str
    updated_at: str


class CreateDeckCommand(BaseModel):
    name: str
