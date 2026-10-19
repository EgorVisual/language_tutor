from typing import Any
from datetime import datetime, timezone

from ai_language_tutor.response_parser import TutorResponseParser
from ai_language_tutor.domain.difficulty import FOCUS_ANY
from ai_language_tutor.domain.models.card import Card
from ai_language_tutor.services.cards.utils.scheduler import Grade, SM2Scheduler
from ai_language_tutor.services.cards.utils.card_utils import extract_new_word_items
from ai_language_tutor.services.decks.daily_goal.service import DailyGoalService
from ai_language_tutor.services.cards.mappers.card_mapper import card_to_dict
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
from ai_language_tutor.services.cards.utils.session_ordering import order_session
from ai_language_tutor.services.decks.translation.translator import WordTranslator
from ai_language_tutor.services.decks.translation.openrouter_translator import OpenRouterWordTranslator


class CardAlreadyExistsError(Exception):
    pass


class DeckNotFoundError(Exception):
    pass


class TranslationUnavailableError(Exception):
    pass


class CardService:
    def __init__(
        self,
        repository: CardRepository,
        scheduler: SM2Scheduler | None = None,
        parser: TutorResponseParser | None = None,
        deck_repository: DeckRepository | None = None,
        translator: WordTranslator | None = None,
        daily_goal_service: DailyGoalService | None = None,
    ) -> None:
        self._repository = repository
        self._scheduler = scheduler or SM2Scheduler()
        self._parser = parser or TutorResponseParser()
        self._deck_repository = deck_repository or DeckRepository()
        self._translator = translator or OpenRouterWordTranslator()
        self._daily_goal_service = daily_goal_service or DailyGoalService(
            deck_repository=self._deck_repository,
            card_repository=self._repository,
        )

    def collect_from_exchange(self, assistant_raw_text: str, user_id: str) -> int:
        new_words = extract_new_word_items(assistant_raw_text, self._parser)
        default_deck = self._deck_repository.get_or_create_default(user_id)
        added = 0
        for item in new_words:
            front = item["word"].strip()
            if not front or self._repository.get_by_front(front, default_deck.id, user_id) is not None:
                continue
            self._repository.create(
                front=front,
                back=item["meaning"].strip(),
                deck_id=default_deck.id,
            )
            added += 1
        return added

    def list_cards(self, user_id: str, deck_id: int | None = None) -> list[dict[str, Any]]:
        if deck_id is not None and self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        return [card_to_dict(card) for card in self._repository.fetch_all(deck_id, user_id)]

    def get_due(self, deck_id: int, user_id: str, limit: int = 20) -> list[dict[str, Any]]:
        if self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        now = datetime.now(timezone.utc)
        return [card_to_dict(card) for card in self._repository.get_due(deck_id, limit, now)]

    def build_session(
        self,
        deck_id: int,
        user_id: str,
        limit: int,
        new_pct: int,
        learning_pct: int,
        difficulty_focus: str = FOCUS_ANY,
    ) -> list[dict[str, Any]]:
        if self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        now = datetime.now(timezone.utc)
        new_count = limit * new_pct // 100
        learning_count = limit * learning_pct // 100
        review_count = limit - new_count - learning_count

        new_cards = self._repository.get_due_new(deck_id, new_count, now, difficulty_focus=difficulty_focus)
        learning_cards = self._repository.get_due_learning(
            deck_id, learning_count, now, difficulty_focus=difficulty_focus
        )
        review_cards = self._repository.get_due_review(
            deck_id, review_count, now, difficulty_focus=difficulty_focus
        )

        taken_ids = [c.id for c in new_cards + learning_cards + review_cards]

        extra_learning: list[Card] = []
        extra_review: list[Card] = []
        extra_any: list[Card] = []
        if len(taken_ids) < limit:
            shortfall = limit - len(taken_ids)
            extra_learning = self._repository.get_due_learning(
                deck_id, shortfall, now, exclude_ids=list(taken_ids), difficulty_focus=difficulty_focus
            )
            taken_ids.extend(c.id for c in extra_learning)
        if len(taken_ids) < limit:
            shortfall = limit - len(taken_ids)
            extra_review = self._repository.get_due_review(
                deck_id, shortfall, now, exclude_ids=list(taken_ids), difficulty_focus=difficulty_focus
            )
            taken_ids.extend(c.id for c in extra_review)
        if len(taken_ids) < limit:
            shortfall = limit - len(taken_ids)
            extra_any = self._repository.get_any(
                deck_id, shortfall, now, exclude_ids=list(taken_ids), difficulty_focus=difficulty_focus
            )

        cards = new_cards + learning_cards + review_cards + extra_learning + extra_review + extra_any
        ordered = order_session(cards, difficulty_focus)
        return [card_to_dict(card) for card in ordered]

    def stats(self, user_id: str, deck_id: int | None = None) -> dict[str, int]:
        if deck_id is not None and self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        now = datetime.now(timezone.utc)
        return self._repository.count_stats(deck_id, now, user_id)  # type: ignore[no-any-return]

    def create_card(
        self,
        front: str,
        back: str,
        deck_id: int,
        example: str | None = None,
        transcription: str | None = None,
        difficulty: int | None = None,
        part_of_speech: str | None = None,
        translation: str | None = None,
        user_id: str | None = None,
    ) -> dict[str, Any]:
        if self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        if self._repository.get_by_front(front, deck_id, user_id) is not None:
            raise CardAlreadyExistsError(front)
        card = self._repository.create(
            front=front,
            back=back,
            deck_id=deck_id,
            example=example,
            transcription=transcription,
            difficulty=difficulty,
            part_of_speech=part_of_speech,
            translation=translation,
        )
        return card_to_dict(card)

    def update_card(
        self,
        card_id: int,
        front: str,
        back: str,
        user_id: str,
        example: str | None = None,
        transcription: str | None = None,
        difficulty: int | None = None,
        part_of_speech: str | None = None,
        translation: str | None = None,
    ) -> dict[str, Any] | None:
        card = self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return None

        existing = self._repository.get_by_front(front, card.deck_id or 0, user_id)
        if existing is not None and existing.id != card_id:
            raise CardAlreadyExistsError(front)

        card.front = front
        card.back = back
        card.translation = translation
        card.example = example
        card.transcription = transcription
        card.difficulty = difficulty
        card.part_of_speech = part_of_speech
        self._repository.save(card)
        return card_to_dict(card)

    def translate_card(self, card_id: int, user_id: str) -> dict[str, Any] | None:
        card = self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return None
        if card.translation:
            return card_to_dict(card)

        translated = self._translator.translate_batch([(card.front, card.back)])
        if not translated:
            raise TranslationUnavailableError(card_id)

        card.translation = translated[0].translation
        self._repository.save(card)
        return card_to_dict(card)

    def review_card(self, card_id: int, user_id: str, grade: Grade) -> dict[str, Any] | None:
        card = self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return None

        outcome = self._scheduler.review(
            repetitions=card.repetitions,
            ease_factor=card.ease_factor,
            interval_minutes=card.interval_minutes,
            grade=grade,
        )
        card.repetitions = outcome.repetitions
        card.ease_factor = outcome.ease_factor
        card.interval_minutes = outcome.interval_minutes
        card.due_at = outcome.due_at
        card.review_count = (card.review_count or 0) + 1
        if grade is Grade.AGAIN:
            card.lapses = (card.lapses or 0) + 1
        self._repository.save(card)

        goal_progress = None
        if grade is not Grade.AGAIN and card.deck_id is not None:
            goal_progress = self._daily_goal_service.record_review(card.id, card.deck_id, user_id)

        return {
            "card_id": card.id,
            "grade": grade.value,
            "interval_minutes": outcome.interval_minutes,
            "due_at": outcome.due_at.isoformat(),
            "daily_goal": goal_progress,
        }

    def delete_card(self, card_id: int, user_id: str) -> bool:
        card = self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return False
        return self._repository.delete(card_id)  # type: ignore[no-any-return]
