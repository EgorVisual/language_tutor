from datetime import datetime, timezone

from ai_language_tutor.domain.difficulty import FOCUS_ANY, difficulty_rank
from ai_language_tutor.domain.models.card import Card
from ai_language_tutor.services.cards.utils.card_status import CardStatus, card_status


_CATEGORY_ORDER = (CardStatus.NEW, CardStatus.LEARNING)


def order_session(cards: list[Card], focus: str, now: datetime | None = None) -> list[Card]:
    if focus == FOCUS_ANY or len(cards) <= 1:
        return list(cards)

    grouped: dict[int, list[Card]] = {}
    for card in cards:
        grouped.setdefault(difficulty_rank(card.difficulty, focus), []).append(card)

    ordered: list[Card] = []
    for rank in sorted(grouped):
        ordered.extend(_interleave(grouped[rank], now))
    return ordered


def _interleave(cards: list[Card], now: datetime | None = None) -> list[Card]:
    current = now or datetime.now(timezone.utc)
    groups: dict[CardStatus, list[Card]] = {category: [] for category in _CATEGORY_ORDER}
    for card in cards:
        status = card_status(card, current)
        if status is CardStatus.WAITING:
            continue
        groups[status].append(card)
    for bucket in groups.values():
        bucket.sort(key=lambda card: card.due_at)

    result: list[Card] = []
    while True:
        added = False
        for category in _CATEGORY_ORDER:
            bucket = groups[category]
            if bucket:
                result.append(bucket.pop(0))
                added = True
        if not added:
            return result
