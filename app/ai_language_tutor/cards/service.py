from typing import Any, Optional
from datetime import datetime, timezone

from ai_language_tutor.cards.models import Card
from ai_language_tutor.cards.scheduler import Grade, SM2Scheduler
from ai_language_tutor.response_parser import TutorResponseParser
from ai_language_tutor.cards.repository import CardRepository
from ai_language_tutor.decks.repository import DeckRepository


class CardAlreadyExistsError(Exception):
    pass


class DeckNotFoundError(Exception):
    pass


def _serialize_card(card: Card) -> dict[str, Any]:
    return {
        "id": card.id,
        "front": card.front,
        "back": card.back,
        "example": card.example,
        "deck_id": card.deck_id,
        "ease_factor": card.ease_factor,
        "interval_days": card.interval_days,
        "repetitions": card.repetitions,
        "due_at": card.due_at.isoformat(),
        "created_at": card.created_at.isoformat(),
    }


class CardService:
    def __init__(
        self,
        repository: CardRepository,
        scheduler: Optional[SM2Scheduler] = None,
        parser: Optional[TutorResponseParser] = None,
        deck_repository: Optional[DeckRepository] = None,
    ) -> None:
        self._repository = repository
        self._scheduler = scheduler or SM2Scheduler()
        self._parser = parser or TutorResponseParser()
        self._deck_repository = deck_repository or DeckRepository()

    def collect_from_exchange(self, assistant_raw_text: str) -> int:
        new_words = self._parser.parse(assistant_raw_text)["new_words"]
        default_deck = self._deck_repository.get_or_create_default()
        added = 0
        for item in new_words:
            front = item["word"].strip()
            if not front or self._repository.get_by_front(front, default_deck.id) is not None:
                continue
            self._repository.create(
                front=front,
                back=item["meaning"].strip(),
                deck_id=default_deck.id,
            )
            added += 1
        return added

    def list_cards(self, deck_id: Optional[int] = None) -> list[dict[str, Any]]:
        return [_serialize_card(card) for card in self._repository.fetch_all(deck_id)]

    def get_due(self, deck_id: int, limit: int = 20) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [_serialize_card(card) for card in self._repository.get_due(deck_id, limit, now)]

    def stats(self, deck_id: Optional[int] = None) -> dict[str, int]:
        now = datetime.now(timezone.utc)
        return self._repository.count_stats(deck_id, now)  # type: ignore[no-any-return]

    def create_card(
        self,
        front: str,
        back: str,
        deck_id: int,
        example: Optional[str] = None,
    ) -> dict[str, Any]:
        if self._deck_repository.get_by_id(deck_id) is None:
            raise DeckNotFoundError(deck_id)
        if self._repository.get_by_front(front, deck_id) is not None:
            raise CardAlreadyExistsError(front)
        card = self._repository.create(front=front, back=back, deck_id=deck_id, example=example)
        return _serialize_card(card)

    def update_card(
        self,
        card_id: int,
        front: str,
        back: str,
        example: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        card = self._repository.get_by_id(card_id)
        if card is None:
            return None

        existing = self._repository.get_by_front(front, card.deck_id or 0)
        if existing is not None and existing.id != card_id:
            raise CardAlreadyExistsError(front)

        card.front = front
        card.back = back
        card.example = example
        self._repository.save(card)
        return _serialize_card(card)

    def review_card(self, card_id: int, grade: Grade) -> Optional[dict[str, Any]]:
        card = self._repository.get_by_id(card_id)
        if card is None:
            return None

        outcome = self._scheduler.review(
            repetitions=card.repetitions,
            ease_factor=card.ease_factor,
            interval_days=card.interval_days,
            grade=grade,
        )
        card.repetitions = outcome.repetitions
        card.ease_factor = outcome.ease_factor
        card.interval_days = outcome.interval_days
        card.due_at = outcome.due_at
        self._repository.save(card)

        return {
            "card_id": card.id,
            "grade": grade.value,
            "interval_days": outcome.interval_days,
            "due_at": outcome.due_at.isoformat(),
        }

    def delete_card(self, card_id: int) -> bool:
        return self._repository.delete(card_id)  # type: ignore[no-any-return]