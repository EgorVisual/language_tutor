
from pydantic import Field, BaseModel
from core.config import SETTINGS
from ai_language_tutor.languages.validation import OptionalLanguageCodeMixin
from ai_language_tutor.chat_generator.schemes import ChatMessage


class TutorChatRequestPayload(OptionalLanguageCodeMixin):
    model: str = Field(default=SETTINGS.OPENROUTER.DEFAULT_MODEL, description="Модель")
    streaming: bool = Field(default=False, description="Включить ли Streaming мод")
    messages: list[ChatMessage] = Field(default_factory=list, description="Список сообщений")
    conversation_id: str | None = Field(default=None, description="ID диалога для сохранения истории")
    language: str | None = Field(default=None, description="Язык изучаемого материала для нового диалога")


class NewWord(BaseModel):
    word: str
    meaning: str


class TutorChatResponse(BaseModel):
    answer: str
    correction: str | None = None
    why: str | None = None
    upgrade: str | None = None
    new_words: list[NewWord] = []
