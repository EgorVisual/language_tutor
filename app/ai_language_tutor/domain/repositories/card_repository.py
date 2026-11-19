from typing import Any
from datetime import datetime, timezone

from sqlalchemy import case, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..card import Card
from ..deck import Deck
from ..difficulty import FOCUS_ANY, again_rank_expression, difficulty_rank_expression
from ...services.cards.utils.card_status import CardStatus, sql_is_new, sql_is_seen, sql_is_waiting, sql_is_learning


def _focus_order(focus: str) -> list[Any]:
    if focus == FOCUS_ANY:
        return []
    return [difficulty_rank_expression(focus), again_rank_expression(focus)]


def status_predicate(status: CardStatus, now: datetime) -> Any:
    if status is CardStatus.NEW:
        return sql_is_new()
    if status is CardStatus.LEARNING:
        return sql_is_learning(now)
    return sql_is_waiting(now)


class CardRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(
        self,
        front: str,
        back: str,
        deck_id: int,
        example: str | None = None,
        transcription: str | None = None,
        difficulty: int | None = None,
        part_of_speech: str | None = None,
        translations: dict[str, str] | None = None,
    ) -> Card:
        card = Card(
            front=front,
            back=back,
            translations=dict(translations or {}),
            example=example,
            deck_id=deck_id,
            transcription=transcription,
            difficulty=difficulty,
            part_of_speech=part_of_speech,
        )
        self._session.add(card)
        await self._session.commit()
        await self._session.refresh(card)
        return card

    async def get_by_front(self, front: str, deck_id: int, user_id: str | None = None) -> Card | None:
        if user_id is not None:
            deck = (
                (await self._session.execute(select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id)))
                .scalars()
                .first()
            )
            if deck is None:
                return None
        result = await self._session.execute(
            select(Card).where(Card.deck_id == deck_id, func.lower(Card.front) == front.lower())
        )
        return result.scalars().first()

    async def get_by_front_and_back(
        self,
        front: str,
        deck_id: int,
        back: str,
        user_id: str | None = None,
    ) -> Card | None:
        if user_id is not None:
            deck = (
                (await self._session.execute(select(Deck).where(Deck.id == deck_id, Deck.user_id == user_id)))
                .scalars()
                .first()
            )
            if deck is None:
                return None
        result = await self._session.execute(
            select(Card).where(
                Card.deck_id == deck_id,
                func.lower(Card.front) == front.lower(),
                func.lower(Card.back) == back.lower(),
            )
        )
        return result.scalars().first()

    async def get_by_id(self, card_id: int) -> Card | None:
        result = await self._session.execute(select(Card).where(Card.id == card_id))
        return result.scalars().first()

    async def get_by_id_for_user(self, card_id: int, user_id: str) -> Card | None:
        result = await self._session.execute(
            select(Card).join(Deck, Card.deck_id == Deck.id).where(Card.id == card_id, Deck.user_id == user_id)
        )
        return result.scalars().first()

    async def fetch_all(
        self,
        deck_id: int | None = None,
        user_id: str | None = None,
        status: CardStatus | None = None,
        now: datetime | None = None,
    ) -> list[Card]:
        query = select(Card)
        if deck_id is not None:
            query = query.where(Card.deck_id == deck_id)
        if user_id is not None:
            query = query.join(Deck, Card.deck_id == Deck.id).where(Deck.user_id == user_id)
        if status is not None:
            current = now or datetime.now(timezone.utc)
            query = query.where(status_predicate(status, current))
        result = await self._session.execute(query.order_by(Card.due_at.asc()))
        return list(result.scalars().all())

    async def fetch_unscored(self, deck_id: int) -> list[Card]:
        result = await self._session.execute(
            select(Card).where(Card.deck_id == deck_id, Card.difficulty.is_(None)).order_by(Card.due_at.asc())
        )
        return list(result.scalars().all())

    async def get_due(self, deck_id: int, limit: int, now: datetime) -> list[Card]:
        result = await self._session.execute(
            select(Card).where(Card.deck_id == deck_id, Card.due_at <= now).order_by(Card.due_at).limit(limit)
        )
        return list(result.scalars().all())

    async def get_due_new(
        self,
        deck_id: int,
        limit: int,
        now: datetime,
        exclude_ids: list[int] | None = None,
        difficulty_focus: str = FOCUS_ANY,
    ) -> list[Card]:
        filters = [
            Card.deck_id == deck_id,
            Card.due_at <= now,
            sql_is_new(),
        ]
        if exclude_ids:
            filters.append(Card.id.notin_(exclude_ids))
        query = select(Card).where(*filters).order_by(*_focus_order(difficulty_focus), Card.due_at).limit(limit)
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_due_learning(
        self,
        deck_id: int,
        limit: int,
        now: datetime,
        exclude_ids: list[int] | None = None,
        difficulty_focus: str = FOCUS_ANY,
    ) -> list[Card]:
        filters = [
            Card.deck_id == deck_id,
            sql_is_learning(now),
        ]
        if exclude_ids:
            filters.append(Card.id.notin_(exclude_ids))
        query = select(Card).where(*filters).order_by(*_focus_order(difficulty_focus), Card.due_at).limit(limit)
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def get_any(
        self,
        deck_id: int,
        limit: int,
        now: datetime,
        exclude_ids: list[int] | None = None,
        difficulty_focus: str = FOCUS_ANY,
    ) -> list[Card]:
        filters = [Card.deck_id == deck_id, Card.due_at <= now]
        if exclude_ids:
            filters.append(Card.id.notin_(exclude_ids))
        priority = case((sql_is_learning(now), 0), (sql_is_seen(), 1), else_=2)
        query = (
            select(Card).where(*filters).order_by(*_focus_order(difficulty_focus), priority, Card.due_at).limit(limit)
        )
        result = await self._session.execute(query)
        return list(result.scalars().all())

    async def count_stats(self, deck_id: int | None, now: datetime, user_id: str | None = None) -> dict[str, int]:
        def base() -> Any:
            query = select(func.count()).select_from(Card)
            if user_id is not None:
                query = query.join(Deck, Card.deck_id == Deck.id).where(Deck.user_id == user_id)
            if deck_id is not None:
                query = query.where(Card.deck_id == deck_id)
            return query

        total = int((await self._session.execute(base())).scalar_one())
        new_count = int((await self._session.execute(base().where(sql_is_new()))).scalar_one())
        learning = int((await self._session.execute(base().where(sql_is_seen()))).scalar_one())
        due = int((await self._session.execute(base().where(Card.due_at <= now))).scalar_one())
        return {"total": total, "new": new_count, "learning": learning, "due": due}

    async def save(self, card: Card) -> None:
        await self._session.merge(card)
        await self._session.commit()

    async def update_difficulty(self, card_id: int, value: int) -> bool:
        card = (await self._session.execute(select(Card).where(Card.id == card_id))).scalars().first()
        if card is None:
            return False
        card.difficulty = value  # type: ignore[assignment]
        await self._session.commit()
        return True

    async def update_translation(self, card_id: int, value: str, language: str) -> bool:
        card = (await self._session.execute(select(Card).where(Card.id == card_id))).scalars().first()
        if card is None:
            return False
        translations = dict(card.translations or {})
        translations[language] = value
        card.translations = translations  # type: ignore[assignment]
        await self._session.commit()
        return True

    async def delete(self, card_id: int) -> bool:
        card = (await self._session.execute(select(Card).where(Card.id == card_id))).scalars().first()
        if card is None:
            return False
        await self._session.delete(card)
        await self._session.commit()
        return True
