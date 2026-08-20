from typing import Any, Optional
from datetime import datetime, timezone

from ai_language_tutor.domain.repositories.deck_repository import DeckRepository

from ai_language_tutor.services.decks.mappers.deck_mapper import deck_to_dict


class DeckService:
    def __init__(self, repository: DeckRepository) -> None:
        self._repository = repository

    def create_deck(self, name: str) -> dict[str, Any]:
        deck = self._repository.create(name)
        return deck_to_dict(deck)

    def list_decks(self) -> list[dict[str, Any]]:
        now = datetime.now(timezone.utc)
        return [
            deck_to_dict(deck, card_count=total, due_count=due)
            for deck, total, due in self._repository.fetch_with_stats(now)
        ]

    def get_deck(self, deck_id: int) -> Optional[dict[str, Any]]:
        deck = self._repository.get_by_id(deck_id)
        if deck is None:
            return None
        return deck_to_dict(deck)

    def rename_deck(self, deck_id: int, name: str) -> bool:
        return self._repository.rename(deck_id, name)  # type: ignore[no-any-return]

    def delete_deck(self, deck_id: int) -> bool:
        return self._repository.delete(deck_id)  # type: ignore[no-any-return]
