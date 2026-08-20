from typing import Any

from ai_language_tutor.domain.models.deck import Deck


class DeckMapper:
    @staticmethod
    def to_dict(deck: Deck, card_count: int = 0, due_count: int = 0) -> dict[str, Any]:
        return {
            "id": deck.id,
            "name": deck.name,
            "card_count": card_count,
            "due_count": due_count,
            "created_at": deck.created_at.isoformat(),
            "updated_at": deck.updated_at.isoformat(),
        }


deck_to_dict = DeckMapper.to_dict
