from typing import Any
from datetime import datetime, timezone

from ai_language_tutor.domain.card import Card
from ai_language_tutor.response_parser import TutorResponseParser
from ai_language_tutor.languages.registry import DEFAULT_SUPPORT_LANGUAGE, DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.services.cards.utils.scheduler import Grade, SM2Scheduler
from ai_language_tutor.services.cards.utils.card_utils import extract_new_word_items
from ai_language_tutor.services.cards.utils.card_status import CardStatus
from ai_language_tutor.services.cards.mappers.card_mapper import card_to_dict
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.deck_repository import DeckRepository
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
        gamification_service: GamificationService | None = None,
        activity_log_service: ActivityLogService | None = None,
    ) -> None:
        self._repository = repository
        self._scheduler = scheduler or SM2Scheduler()
        self._parser = parser or TutorResponseParser()
        self._deck_repository = deck_repository
        self._translator = translator or OpenRouterWordTranslator()
        self._gamification_service = gamification_service
        self._activity_log_service = activity_log_service

    async def collect_from_exchange(
        self,
        assistant_raw_text: str,
        user_id: str,
        deck_id: int | None = None,
        language: str = DEFAULT_LEARNING_LANGUAGE,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> int:
        new_words = extract_new_word_items(assistant_raw_text, self._parser)
        target_deck = await self._resolve_target_deck(user_id, deck_id, language)
        added = 0
        for item in new_words:
            front = item["word"].strip()
            if not front or await self._repository.get_by_front(front, target_deck.id, user_id) is not None:
                continue
            await self._repository.create(
                front=front,
                back=item["meaning"].strip(),
                deck_id=target_deck.id,
                translations={support_language: item["meaning"].strip()},
                is_draft=True,
            )
            added += 1
        return added

    async def _resolve_target_deck(self, user_id: str, deck_id: int | None, language: str) -> Any:
        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        if deck_id is not None:
            deck = await self._deck_repository.get_by_id(deck_id, user_id)
            if deck is not None:
                return deck
        return await self._deck_repository.get_or_create_default_for_language(user_id, language)

    async def list_cards(
        self,
        user_id: str,
        deck_id: int | None = None,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
        status: CardStatus | None = None,
        drafts_only: bool = False,
    ) -> list[dict[str, Any]]:
        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        if deck_id is not None and await self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        now = datetime.now(timezone.utc)
        cards = await self._repository.fetch_all(deck_id, user_id, status, now, drafts_only)
        return [card_to_dict(card, support_language, now) for card in cards]

    async def get_due(
        self,
        deck_id: int,
        user_id: str,
        limit: int = 20,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> list[dict[str, Any]]:
        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        now = datetime.now(timezone.utc)
        cards = await self._repository.get_due(deck_id, limit, now)
        return [card_to_dict(card, support_language, now) for card in cards]

    async def build_session(
        self,
        deck_id: int,
        user_id: str,
        limit: int,
        new_pct: int,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> list[dict[str, Any]]:
        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        now = datetime.now(timezone.utc)
        new_count = limit * new_pct // 100
        learning_count = limit - new_count

        new_cards = await self._repository.get_due_new(deck_id, new_count, now)
        learning_cards = await self._repository.get_due_learning(deck_id, learning_count, now)

        taken_ids = [c.id for c in new_cards + learning_cards]

        extra_learning: list[Card] = []
        extra_any: list[Card] = []
        if len(taken_ids) < limit:
            shortfall = limit - len(taken_ids)
            extra_learning = await self._repository.get_due_learning(
                deck_id, shortfall, now, exclude_ids=list(taken_ids)
            )
            taken_ids.extend(c.id for c in extra_learning)
        if len(taken_ids) < limit:
            shortfall = limit - len(taken_ids)
            extra_any = await self._repository.get_any(deck_id, shortfall, now, exclude_ids=list(taken_ids))

        cards = new_cards + learning_cards + extra_learning + extra_any
        return [card_to_dict(card, support_language, now) for card in cards]

    async def stats(self, user_id: str, deck_id: int | None = None) -> dict[str, int]:
        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        if deck_id is not None and await self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        now = datetime.now(timezone.utc)
        return await self._repository.count_stats(deck_id, now, user_id)  # type: ignore[no-any-return]

    async def create_card(
        self,
        front: str,
        back: str | None,
        deck_id: int,
        example: str | None = None,
        transcription: str | None = None,
        part_of_speech: str | None = None,
        translation: str | None = None,
        user_id: str | None = None,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
        is_draft: bool = False,
    ) -> dict[str, Any]:
        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        if await self._deck_repository.get_by_id(deck_id, user_id) is None:
            raise DeckNotFoundError(deck_id)
        normalized_back = back.strip() if back else None
        if not is_draft and not normalized_back:
            raise ValueError("back is required for a ready card")
        if await self._repository.get_by_front_and_back(front, deck_id, normalized_back or "", user_id) is not None:
            raise CardAlreadyExistsError(front)
        translations = {support_language: translation} if translation else {}
        card = await self._repository.create(
            front=front,
            back=normalized_back,
            deck_id=deck_id,
            example=example,
            transcription=transcription,
            part_of_speech=part_of_speech,
            translations=translations,
            is_draft=is_draft,
        )
        return card_to_dict(card, support_language)  # type: ignore[no-any-return]

    async def update_card(
        self,
        card_id: int,
        front: str,
        back: str,
        user_id: str,
        example: str | None = None,
        transcription: str | None = None,
        part_of_speech: str | None = None,
        translation: str | None = None,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> dict[str, Any] | None:
        card = await self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return None

        existing = await self._repository.get_by_front_and_back(front, card.deck_id or 0, back, user_id)
        if existing is not None and existing.id != card_id:
            raise CardAlreadyExistsError(front)

        translations = dict(card.translations or {})
        if translation:
            translations[support_language] = translation
        else:
            translations.pop(support_language, None)

        card.front = front
        card.back = back
        card.translations = translations
        card.example = example
        card.transcription = transcription
        card.part_of_speech = part_of_speech
        await self._repository.save(card)
        return card_to_dict(card, support_language)  # type: ignore[no-any-return]

    async def create_card_from_selection(
        self,
        front: str,
        value: str,
        deck_id: int,
        sentence: str | None = None,
        translation: str | None = None,
        user_id: str | None = None,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> tuple[dict[str, Any], bool]:
        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        deck = await self._deck_repository.get_by_id(deck_id, user_id)
        if deck is None:
            raise DeckNotFoundError(deck_id)

        back = value.strip()
        if translation is None or not translation.strip():
            translated = await self._translator.translate_batch(
                [(front, sentence or "")],
                source_language=deck.language,
                target_language=support_language,
            )
            translation = translated[0].translation if translated else None
        else:
            translation = translation.strip()

        existing = await self._repository.get_by_front_and_back(
            front=front,
            deck_id=deck_id,
            back=back,
            user_id=user_id,
        )
        if existing is not None:
            if sentence is not None and sentence != existing.example:
                existing.example = sentence
                await self._repository.save(existing)
            return card_to_dict(existing, support_language), False

        translations = {support_language: translation} if translation else {}
        card = await self._repository.create(
            front=front,
            back=back,
            deck_id=deck_id,
            example=sentence,
            translations=translations,
            is_draft=True,
        )
        return card_to_dict(card, support_language), True

    async def promote_card(
        self,
        card_id: int,
        user_id: str,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> dict[str, Any] | None:
        card = await self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return None
        card.is_draft = False
        await self._repository.save(card)
        return card_to_dict(card, support_language)  # type: ignore[no-any-return]

    async def translate_card(
        self,
        card_id: int,
        user_id: str,
        support_language: str = DEFAULT_SUPPORT_LANGUAGE,
    ) -> dict[str, Any] | None:
        card = await self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return None

        translations = dict(card.translations or {})
        if translations.get(support_language):
            return card_to_dict(card, support_language)  # type: ignore[no-any-return]

        if self._deck_repository is None:
            raise RuntimeError("deck_repository is not configured")
        deck = await self._deck_repository.get_by_id(card.deck_id, user_id) if card.deck_id else None
        source_language = deck.language if deck is not None else DEFAULT_LEARNING_LANGUAGE

        translated = await self._translator.translate_batch(
            [(card.front, card.back)],
            source_language=source_language,
            target_language=support_language,
        )
        if not translated:
            raise TranslationUnavailableError(card_id)

        translations[support_language] = translated[0].translation
        card.translations = translations
        await self._repository.save(card)
        return card_to_dict(card, support_language)  # type: ignore[no-any-return]

    async def review_card(self, card_id: int, user_id: str, grade: Grade) -> dict[str, Any] | None:
        card = await self._repository.get_by_id_for_user(card_id, user_id)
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
        await self._repository.save(card)

        if self._activity_log_service is None:
            raise RuntimeError("activity_log_service is not configured")
        await self._activity_log_service.record_card_review(user_id, card.id, grade.value)

        xp_gained = 0
        if grade is not Grade.AGAIN:
            if self._gamification_service is None:
                raise RuntimeError("gamification_service is not configured")
            xp_gained = await self._gamification_service.award_card_review(
                user_id,
                f"{card.id}:{card.review_count}",
            )

        return {
            "card_id": card.id,
            "grade": grade.value,
            "interval_minutes": outcome.interval_minutes,
            "due_at": outcome.due_at.isoformat(),
            "xp_gained": xp_gained,
        }

    async def delete_card(self, card_id: int, user_id: str) -> bool:
        card = await self._repository.get_by_id_for_user(card_id, user_id)
        if card is None:
            return False
        return await self._repository.delete(card_id)  # type: ignore[no-any-return]
