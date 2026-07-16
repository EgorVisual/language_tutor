from pydantic import Field, BaseModel
from core.config import SETTINGS


class ChatMessage(BaseModel):
    role: str = "user"
    content: str


class ChatPayload(BaseModel):
    model_name: str = SETTINGS.OPENROUTER.DEFAULT_MODEL
    streaming: bool = False
    messages: list[ChatMessage] = Field(default_factory=list)
