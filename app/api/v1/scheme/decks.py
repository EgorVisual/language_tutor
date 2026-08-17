from pydantic import Field, BaseModel


class DeckRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)