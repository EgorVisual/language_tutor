from typing import Any

from ai_language_tutor.domain.models.deck import Deck


class DeckMapper:
    @staticmethod
    def to_dict(
        deck: Deck,
        card_count: int = 0,
        due_count: int = 0,
        avg_difficulty: float | None = None,
        scored_count: int = 0,
        unscored_count: int = 0,
    ) -> dict[str, Any]:
        return {
            "id": deck.id,
            "name": deck.name,
            "language": deck.language,
            "card_count": card_count,
            "due_count": due_count,
            "avg_difficulty": avg_difficulty,
            "scored_count": scored_count,
            "unscored_count": unscored_count,
            "created_at": deck.created_at.isoformat(),
            "updated_at": deck.updated_at.isoformat(),
        }


def deck_to_dict(
    deck: Deck,
    card_count: int = 0,
    due_count: int = 0,
    avg_difficulty: float | None = None,
    scored_count: int = 0,
    unscored_count: int = 0,
) -> dict[str, Any]:
    return DeckMapper.to_dict(
        deck,
        card_count=card_count,
        due_count=due_count,
        avg_difficulty=avg_difficulty,
        scored_count=scored_count,
        unscored_count=unscored_count,
    )
