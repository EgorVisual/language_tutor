from ai_language_tutor.domain.models.card import Card


TARGET_WORD_QUOTAS: dict[str, int] = {
    "small": 6,
    "medium": 12,
    "large": 20,
}

HARD_EASE_THRESHOLD = 2.3


def _quota_for(size: str) -> int:
    return TARGET_WORD_QUOTAS.get(size, TARGET_WORD_QUOTAS["medium"])


def select_target_words(cards: list[Card], size: str) -> list[str]:
    """Отбирает персонально сложные слова из карточек деки.

    Порядок приоритета: сложные по доле again (review_count>0) → новые (review_count==0) → тяжёлые (ease_factor<2.3).
    """
    quota = _quota_for(size)
    again_ratio = sorted(
        (c for c in cards if c.review_count > 0),
        key=lambda c: (c.lapses / c.review_count, c.lapses, c.created_at),
        reverse=True,
    )
    new_cards = sorted(
        (c for c in cards if c.review_count == 0),
        key=lambda c: c.created_at,
        reverse=True,
    )
    hard = sorted(
        (c for c in cards if c.ease_factor is not None and c.ease_factor < HARD_EASE_THRESHOLD),
        key=lambda c: c.ease_factor,
    )

    selected: list[Card] = []
    seen: set[int] = set()
    for bucket in (again_ratio, new_cards, hard):
        for card in bucket:
            if len(selected) >= quota:
                break
            if card.id in seen:
                continue
            seen.add(card.id)
            selected.append(card)
    return [c.front for c in selected]
