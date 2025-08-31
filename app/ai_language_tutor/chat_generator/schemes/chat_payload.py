from pydantic import Field, BaseModel
from core.config import SETTINGS


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatPayload(BaseModel):
    model_name: str = SETTINGS.OPEN_AI.DEFAULT_MODEL
    messages: list[ChatMessage] = Field(default_factory=list)
