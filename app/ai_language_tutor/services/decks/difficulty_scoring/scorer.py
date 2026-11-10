from abc import ABC, abstractmethod
from dataclasses import dataclass

from ai_language_tutor.languages.registry import (
    DEFAULT_SUPPORT_LANGUAGE,
    DEFAULT_LEARNING_LANGUAGE,
)


@dataclass(frozen=True)
class ScoredWord:
    word: str
    score: int


class DifficultyScorer(ABC):
    @abstractmethod
    async def score_batch(
        self,
        words: list[tuple[str, str]],
        learning_language: str = DEFAULT_LEARNING_LANGUAGE,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> list[ScoredWord]:
        """Возвращает оценки сложности для батча (front, back) пар.

        Включает только успешно распарсенные слова; нераспознанные пропускаются.
        """
        raise NotImplementedError
