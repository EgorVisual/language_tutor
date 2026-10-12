from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class TranslatedWord:
    word: str
    translation: str


class WordTranslator(ABC):
    @abstractmethod
    def translate_batch(self, words: list[tuple[str, str]]) -> list[TranslatedWord]:
        """Возвращает переводы для пар (front, back).

        Включает только успешно распознанные переводы, остальные пропускаются.
        """
        raise NotImplementedError
