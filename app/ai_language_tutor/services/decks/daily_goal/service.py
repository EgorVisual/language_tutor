from core.time_utils import today_msk
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository


class DailyGoalService:
    def __init__(
        self,
        deck_repository: DeckRepository,
        card_repository: CardRepository,
    ) -> None:
        self._deck_repository = deck_repository
        self._card_repository = card_repository

    def get_progress(self, deck_id: int, user_id: str) -> dict | None:
        deck = self._deck_repository.get_by_id(deck_id, user_id)
        if deck is None:
            return None
        return self._build_progress(deck.id, deck.daily_goal, user_id)

    def set_goal(self, deck_id: int, user_id: str, goal: int | None) -> dict | None:
        updated = self._deck_repository.set_daily_goal(deck_id, user_id, goal)
        if not updated:
            return None
        return self.get_progress(deck_id, user_id)

    def record_review(self, card_id: int, deck_id: int | None, user_id: str) -> dict | None:
        if deck_id is None:
            return None
        deck = self._deck_repository.get_by_id(deck_id, user_id)
        if deck is None or deck.daily_goal is None:
            return None
        day = today_msk()
        self._card_repository.mark_daily_goal_counted(card_id, user_id, day)
        return self._build_progress(deck.id, deck.daily_goal, user_id)

    def _build_progress(self, deck_id: int, daily_goal: int | None, user_id: str) -> dict:
        day = today_msk()
        if daily_goal is None:
            reviewed = 0
        else:
            reviewed = self._card_repository.count_daily_goal_counted(deck_id, user_id, day)
        reached = daily_goal is not None and reviewed >= daily_goal
        return {
            "deck_id": deck_id,
            "daily_goal": daily_goal,
            "reviewed": reviewed,
            "reached": reached,
            "msk_date": day.isoformat(),
        }
