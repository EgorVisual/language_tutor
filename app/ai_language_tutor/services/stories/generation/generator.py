from abc import ABC, abstractmethod
from dataclasses import field, dataclass

from ai_language_tutor.domain.story.model import DEFAULT_SIZE_SPECS, DEFAULT_STORY_TEMPERATURE
from ai_language_tutor.languages.registry import (
    DEFAULT_SUPPORT_LANGUAGE,
    DEFAULT_LEARNING_LANGUAGE,
)


@dataclass(frozen=True)
class GeneratedSentence:
    text: str
    translation: str


@dataclass(frozen=True)
class GeneratedQuestion:
    question: str
    options: list[str]
    answer_index: int


@dataclass(frozen=True)
class GeneratedStory:
    title: str
    sentences: list[GeneratedSentence]
    questions: list[GeneratedQuestion] = field(default_factory=list)


@dataclass(frozen=True)
class StoryRequest:
    level: int
    size: str
    target_words: list[str] = field(default_factory=list)
    recent_titles: list[str] = field(default_factory=list)
    genre: str = ""
    genre_custom: str = ""
    setting: str = ""
    tone: str = ""
    preset_instruction: str = ""
    language: str = DEFAULT_LEARNING_LANGUAGE
    translation_language: str = DEFAULT_SUPPORT_LANGUAGE
    question_count: int = 0
    feedback: str = ""
    temperature: float = DEFAULT_STORY_TEMPERATURE
    size_specs: dict[str, tuple[int, int, int, int]] = field(default_factory=lambda: dict(DEFAULT_SIZE_SPECS))


class StoryGenerator(ABC):
    @abstractmethod
    async def generate(self, request: StoryRequest) -> GeneratedStory | None:
        """Генерирует историю по параметрам запроса.

        Возвращает None, если получить валидную историю не удалось.
        """
        raise NotImplementedError
