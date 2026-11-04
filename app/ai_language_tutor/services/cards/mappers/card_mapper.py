from typing import Any
from datetime import datetime, timezone

from ai_language_tutor.domain.difficulty import again_percent
from ai_language_tutor.domain.models.card import Card
from ai_language_tutor.services.cards.utils.card_status import card_status


class CardMapper:
    @staticmethod
    def to_dict(
        card: Card,
        support_language: str | None = None,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        translations = dict(card.translations or {})
        current = now or datetime.now(timezone.utc)
        return {
            "id": card.id,
            "front": card.front,
            "back": card.back,
            "translation": translations.get(support_language) if support_language else None,
            "translations": translations,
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
            "again_percent": again_percent(card.review_count, card.lapses),
            "due_at": card.due_at.isoformat(),
            "created_at": card.created_at.isoformat(),
            "status": card_status(card, current).value,
        }


def card_to_dict(
    card: Card,
    support_language: str | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    return CardMapper.to_dict(card, support_language, now)
