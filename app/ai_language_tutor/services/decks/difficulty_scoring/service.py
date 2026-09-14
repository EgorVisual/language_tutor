from typing import Any

from ai_language_tutor.services.cards.service import DeckNotFoundError
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.services.decks.difficulty_scoring.scorer import ScoredWord, DifficultyScorer


DEFAULT_BATCH_SIZE = 50


def _normalize_word(word: str) -> str:
    return " ".join(word.lower().split())


class DifficultyScoringService:
    def __init__(
        self,
        card_repository: CardRepository,
        deck_repository: DeckRepository,
        scorer: DifficultyScorer,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:
        self._card_repository = card_repository
        self._deck_repository = deck_repository
        self._scorer = scorer
        self._batch_size = batch_size

    def score_deck(
        self, deck_id: int, rescore_all: bool = False, limit: int | None = None
    ) -> dict[str, Any]:
        if self._deck_repository.get_by_id(deck_id) is None:
            raise DeckNotFoundError(deck_id)

        cards = (
            self._card_repository.fetch_all(deck_id)
            if rescore_all
            else self._card_repository.fetch_unscored(deck_id)
        )
        if limit is not None and not rescore_all:
            cards = cards[:limit]
        total = len(cards)
        if total == 0:
            return {"scored": 0, "failed": 0, "total": 0, "rescore_all": rescore_all}

        scored = 0
        failed = 0
        for start in range(0, total, self._batch_size):
            batch = cards[start : start + self._batch_size]
            results = self._scorer.score_batch([(c.front, c.back) for c in batch])
            assignments = self._assign_scores(batch, results)
            for card in batch:
                score = assignments.get(card.id)
                if score is None:
                    failed += 1
                else:
                    self._card_repository.update_difficulty(card.id, score)
                    scored += 1

        return {"scored": scored, "failed": failed, "total": total, "rescore_all": rescore_all}

    def _assign_scores(self, batch: list, results: list[ScoredWord]) -> dict[int, int]:
        assignments: dict[int, int] = {}
        by_word: dict[str, tuple[int, int]] = {}
        for position, item in enumerate(results):
            key = _normalize_word(item.word)
            if key and key not in by_word:
                by_word[key] = (position, item.score)

        used_positions: set[int] = set()
        for card in batch:
            entry = by_word.get(_normalize_word(card.front))
            if entry is not None:
                position, score = entry
                assignments[card.id] = score
                used_positions.add(position)

        for index, card in enumerate(batch):
            if card.id in assignments:
                continue
            if index < len(results) and index not in used_positions:
                assignments[card.id] = results[index].score

        return assignments