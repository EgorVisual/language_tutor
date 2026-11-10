from abc import ABC, abstractmethod
from dataclasses import dataclass

from ai_language_tutor.languages.registry import DEFAULT_SUPPORT_LANGUAGE, DEFAULT_LEARNING_LANGUAGE


@dataclass(frozen=True)
class TranslatedWord:
    word: str
    translation: str


class WordTranslator(ABC):
    @abstractmethod
    async def translate_batch(
        self,
        words: list[tuple[str, str]],
        source_language: str = DEFAULT_LEARNING_LANGUAGE,
        target_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> list[TranslatedWord]:
        """Возвращает переводы для пар (front, back).

        Исходный язык — язык изучаемого материала, целевой — язык поддержки.
        Включает только успешно распознанные переводы, остальные пропускаются.
        """
        raise NotImplementedError
