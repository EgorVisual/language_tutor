from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.story.model import DEFAULT_WORD_QUOTAS


TARGET_WORD_QUOTAS: dict[str, int] = DEFAULT_WORD_QUOTAS

HARD_EASE_THRESHOLD = 2.3


def _quota_for(size: str, word_quotas: dict[str, int]) -> int:
    return word_quotas.get(size, word_quotas["medium"])


def select_target_words(
    cards: list[Card],
    size: str,
    word_quotas: dict[str, int] | None = None,
) -> list[str]:
    """Отбирает персонально сложные слова из карточек деки.

    Порядок приоритета: сложные по доле again (review_count>0) → новые (review_count==0) → тяжёлые (ease_factor<2.3).
    """
    quotas = word_quotas if word_quotas is not None else TARGET_WORD_QUOTAS
    quota = _quota_for(size, quotas)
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
