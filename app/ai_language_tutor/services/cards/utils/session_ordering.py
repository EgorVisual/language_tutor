from ai_language_tutor.domain.difficulty import FOCUS_ANY, difficulty_rank
from ai_language_tutor.domain.models.card import Card


_CATEGORY_ORDER = ("new", "learning", "review")


def card_category(card: Card) -> str:
    if card.repetitions == 0:
        return "new" if card.interval_minutes == 0 else "learning"
    return "review"


def order_session(cards: list[Card], focus: str) -> list[Card]:
    if focus == FOCUS_ANY or len(cards) <= 1:
        return list(cards)

    grouped: dict[int, list[Card]] = {}
    for card in cards:
        grouped.setdefault(difficulty_rank(card.difficulty, focus), []).append(card)

    ordered: list[Card] = []
    for rank in sorted(grouped):
        ordered.extend(_interleave(grouped[rank]))
    return ordered


def _interleave(cards: list[Card]) -> list[Card]:
    groups: dict[str, list[Card]] = {category: [] for category in _CATEGORY_ORDER}
    for card in cards:
        groups[card_category(card)].append(card)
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
