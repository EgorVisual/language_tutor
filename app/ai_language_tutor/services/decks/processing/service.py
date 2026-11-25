from typing import Any
from collections.abc import Callable, Iterator

from ai_language_tutor.domain.card import Card
from ai_language_tutor.languages.registry import DEFAULT_SUPPORT_LANGUAGE, DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.services.cards.service import DeckNotFoundError
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.services.decks.translation.translator import (
    TranslatedWord,
    WordTranslator,
)


DEFAULT_BATCH_SIZE = 50
VALID_OPERATIONS = ("translate",)


def _normalize_word(word: str) -> str:
    return " ".join(word.lower().split())


class DeckProcessingService:
    def __init__(
        self,
        card_repository: CardRepository,
        deck_repository: DeckRepository,
        translator: WordTranslator,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:
        self._card_repository = card_repository
        self._deck_repository = deck_repository
        self._translator = translator
        self._batch_size = batch_size

    async def process_deck(
        self,
        deck_id: int,
        user_id: str,
        operations: list[str],
        overwrite_all: bool = False,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> dict[str, Any]:
        deck = await self._deck_repository.get_by_id(deck_id, user_id)
        if deck is None:
            raise DeckNotFoundError(deck_id)

        source_language = deck.language or DEFAULT_LEARNING_LANGUAGE
        selected = [op for op in VALID_OPERATIONS if op in operations]
        all_cards = await self._card_repository.fetch_all(deck_id, user_id)

        translate_cards = (
            self._select(
                all_cards,
                lambda card: not (card.translations or {}).get(support_language),
                overwrite_all,
            )
            if "translate" in selected
            else []
        )

        translated, translate_failed = await self._translate_cards(translate_cards, source_language, support_language)

        total = len({card.id for card in translate_cards})
        return {
            "translated": translated,
            "failed": translate_failed,
            "total": total,
            "overwrite_all": overwrite_all,
        }

    @staticmethod
    def _select(
        cards: list[Card],
        predicate: Callable[[Card], bool],
        overwrite_all: bool,
    ) -> list[Card]:
        if overwrite_all:
            return list(cards)
        return [card for card in cards if predicate(card)]

    async def _translate_cards(
        self,
        cards: list[Card],
        source_language: str,
        support_language: str,
    ) -> tuple[int, int]:
        translated = 0
        failed = 0
        for batch in self._batches(cards):
            results = await self._translator.translate_batch(
                [(card.front, card.back) for card in batch],
                source_language=source_language,
                target_language=support_language,
            )
            assignments = self._assign(batch, results, lambda item: item.translation)
            for card in batch:
                translation = assignments.get(card.id)
                if translation is None:
                    failed += 1
                else:
                    await self._card_repository.update_translation(card.id, translation, support_language)
                    translated += 1
        return translated, failed

    def _batches(self, cards: list[Card]) -> Iterator[list[Card]]:
        for start in range(0, len(cards), self._batch_size):
            yield cards[start : start + self._batch_size]

    @staticmethod
    def _assign(
        batch: list[Card],
        results: list[TranslatedWord],
        value_of: Callable[[Any], Any],
    ) -> dict[int, Any]:
        assignments: dict[int, Any] = {}
        by_word: dict[str, tuple[int, Any]] = {}
        for position, item in enumerate(results):
            key = _normalize_word(item.word)
            if key and key not in by_word:
                by_word[key] = (position, value_of(item))

        used_positions: set[int] = set()
        for card in batch:
            entry = by_word.get(_normalize_word(card.front))
            if entry is not None:
                position, value = entry
                assignments[card.id] = value
                used_positions.add(position)

        for index, card in enumerate(batch):
            if card.id in assignments:
                continue
            if index < len(results) and index not in used_positions:
                assignments[card.id] = value_of(results[index])

        return assignments
