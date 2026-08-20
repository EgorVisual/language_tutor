from typing import Optional

from pydantic import BaseModel
from ai_language_tutor.prompts.language_tutor.profiles import DEFAULT_PROFILE


class ConversationDTO(BaseModel):
    id: str
    title: str
    profile: str
    blur_enabled: bool
    pronunciation_enabled: bool
    created_at: str
    updated_at: str


class MessageDTO(BaseModel):
    id: int
    conversation_id: str
    role: str
    content: str
    timestamp: str


class CreateConversationCommand(BaseModel):
    profile: str = DEFAULT_PROFILE
    blur_enabled: bool = False
    pronunciation_enabled: bool = True


class UpdateSettingsCommand(BaseModel):
    blur_enabled: Optional[bool] = None
    pronunciation_enabled: Optional[bool] = None
