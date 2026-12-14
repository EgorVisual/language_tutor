from abc import ABC, abstractmethod
import hashlib
from dataclasses import dataclass


VALID_VERDICTS = ("correct", "partial", "incorrect")

MAX_ERRORS = 3

PROMPT_VERSION = "sentence_grading_v2"


@dataclass(frozen=True)
class SentenceGrade:
    verdict: str
    hint: str
    errors: tuple[str, ...] = ()
    rule: str = ""
    corrected_sentence: str = ""
    natural_variant: str | None = None


class SentenceGradingError(Exception):
    """Ошибка оценки предложения через LLM."""


class SentenceGradingService(ABC):
    @abstractmethod
    async def grade(self, word: str, sentence: str, hint_language: str) -> SentenceGrade:
        """Оценивает предложение и возвращает вердикт с подсказкой."""
        raise NotImplementedError


def sentence_grade_cache_key(word: str, sentence: str, hint_language: str) -> str:
    raw = f"{PROMPT_VERSION}\n{word}\n{sentence}\n{hint_language}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
