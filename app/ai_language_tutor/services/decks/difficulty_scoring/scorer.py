from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class ScoredWord:
    word: str
    score: int


class DifficultyScorer(ABC):
    @abstractmethod
    def score_batch(self, words: list[tuple[str, str]]) -> list[ScoredWord]:
        """Возвращает оценки сложности для батча (front, back) пар.

        Включает только успешно распарсенные слова; нераспознанные пропускаются.
        """
        raise NotImplementedError