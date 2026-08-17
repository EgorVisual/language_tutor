from typing import Any, Optional
from datetime import datetime, timezone

from ai_language_tutor.decks.models import Deck
from ai_language_tutor.decks.repository import DeckRepository


def _serialize_deck(deck: Deck, card_count: int = 0, due_count: int = 0) -> dict[str, Any]:
    return {
        "id": deck.id,
        "name": deck.name,
        "card_count": card_count,
        "due_count": due_count,
        "created_at": deck.created_at.isoformat(),
        "updated_at": deck.updated_at.isoformat(),
    }


class DeckService:
    def __init__(self, repository: DeckRepository) -> None:
        self._repository = repository

    def create_deck(self, name: str) -> dict[str, Any]:
        deck = self._repository.create(name)
        return _serialize_deck(deck)

    def list_decks(self) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [
            _serialize_deck(deck, card_count=total, due_count=due)
            for deck, total, due in self._repository.fetch_with_stats(now)
        ]

    def get_deck(self, deck_id: int) -> Optional[dict[str, Any]]:
        deck = self._repository.get_by_id(deck_id)
        if deck is None:
            return None
        return _serialize_deck(deck)

    def rename_deck(self, deck_id: int, name: str) -> bool:
        return self._repository.rename(deck_id, name)  # type: ignore[no-any-return]

    def delete_deck(self, deck_id: int) -> bool:
        return self._repository.delete(deck_id)  # type: ignore[no-any-return]