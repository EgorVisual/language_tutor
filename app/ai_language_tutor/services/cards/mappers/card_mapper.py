from typing import Any

from ai_language_tutor.domain.models.card import Card


class CardMapper:
    @staticmethod
    def to_dict(card: Card) -> dict[str, Any]:
        return {
            "id": card.id,
            "front": card.front,
            "back": card.back,
            "translation": card.translation,
            "example": card.example,
            "transcription": card.transcription,
            "difficulty": card.difficulty,
            "part_of_speech": card.part_of_speech,
            "deck_id": card.deck_id,
            "ease_factor": card.ease_factor,
            "interval_minutes": card.interval_minutes,
            "repetitions": card.repetitions,
            "review_count": card.review_count,
            "lapses": card.lapses,
            "due_at": card.due_at.isoformat(),
            "created_at": card.created_at.isoformat(),
            "learning": card.repetitions == 0 and card.interval_minutes > 0,
        }


card_to_dict = CardMapper.to_dict
