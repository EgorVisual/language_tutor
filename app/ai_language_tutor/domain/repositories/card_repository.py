from typing import Any
from datetime import date, datetime, timezone

from sqlalchemy import case, func
from core.database import engine
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine

from ..difficulty import FOCUS_ANY, difficulty_rank_expression
from ..models.card import Card
from ..models.deck import Deck
from ...services.cards.utils.card_status import CardStatus, sql_is_new, sql_is_seen, sql_is_waiting, sql_is_learning


def _focus_order(focus: str) -> list[Any]:
    expression = difficulty_rank_expression(focus)
    return [] if expression is None else [expression]


def status_predicate(status: CardStatus, now: datetime) -> Any:
    if status is CardStatus.NEW:
        return sql_is_new()
    if status is CardStatus.LEARNING:
        return sql_is_learning(now)
    return sql_is_waiting(now)


class CardRepository:
    def __init__(self, db_engine: Engine | None = None) -> None:
        self._engine = db_engine or engine

    def create(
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
        with Session(self._engine) as session:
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
            session.add(card)
            session.commit()
            session.refresh(card)
            return card

    def get_by_front(self, front: str, deck_id: int, user_id: str | None = None) -> Card | None:
        with Session(self._engine) as session:
            query = session.query(Card).filter(Card.deck_id == deck_id, func.lower(Card.front) == front.lower())
            if user_id is not None:
                deck = session.query(Deck).filter(Deck.id == deck_id, Deck.user_id == user_id).first()
                if deck is None:
                    return None
            return query.first()

    def get_by_id(self, card_id: int) -> Card | None:
        with Session(self._engine) as session:
            return session.query(Card).filter(Card.id == card_id).first()

    def get_by_id_for_user(self, card_id: int, user_id: str) -> Card | None:
        with Session(self._engine) as session:
            return (
                session.query(Card)
                .join(Deck, Card.deck_id == Deck.id)
                .filter(Card.id == card_id, Deck.user_id == user_id)
                .first()
            )

    def fetch_all(
        self,
        deck_id: int | None = None,
        user_id: str | None = None,
        status: CardStatus | None = None,
        now: datetime | None = None,
    ) -> list[Card]:
        with Session(self._engine) as session:
            query = session.query(Card)
            if deck_id is not None:
                query = query.filter(Card.deck_id == deck_id)
            if user_id is not None:
                query = query.join(Deck, Card.deck_id == Deck.id).filter(Deck.user_id == user_id)
            if status is not None:
                current = now or datetime.now(timezone.utc)
                query = query.filter(status_predicate(status, current))
            cards = query.order_by(Card.due_at.asc()).all()
            return cards

    def fetch_unscored(self, deck_id: int) -> list[Card]:
        with Session(self._engine) as session:
            cards = (
                session.query(Card)
                .filter(Card.deck_id == deck_id, Card.difficulty.is_(None))
                .order_by(Card.due_at.asc())
                .all()
            )
            return cards

    def get_due(self, deck_id: int, limit: int, now: datetime) -> list[Card]:
        with Session(self._engine) as session:
            cards = (
                session.query(Card)
                .filter(Card.deck_id == deck_id, Card.due_at <= now)
                .order_by(Card.due_at)
                .limit(limit)
                .all()
            )
            return cards

    def get_due_new(
        self,
        deck_id: int,
        limit: int,
        now: datetime,
        exclude_ids: list[int] | None = None,
        difficulty_focus: str = FOCUS_ANY,
    ) -> list[Card]:
        with Session(self._engine) as session:
            filters = [
                Card.deck_id == deck_id,
                Card.due_at <= now,
                sql_is_new(),
            ]
            if exclude_ids:
                filters.append(Card.id.notin_(exclude_ids))
            query = (
                session.query(Card)
                .filter(*filters)
                .order_by(*_focus_order(difficulty_focus), Card.due_at)
                .limit(limit)
            )
            return query.all()

    def get_due_learning(
        self,
        deck_id: int,
        limit: int,
        now: datetime,
        exclude_ids: list[int] | None = None,
        difficulty_focus: str = FOCUS_ANY,
    ) -> list[Card]:
        with Session(self._engine) as session:
            filters = [
                Card.deck_id == deck_id,
                sql_is_learning(now),
            ]
            if exclude_ids:
                filters.append(Card.id.notin_(exclude_ids))
            query = (
                session.query(Card)
                .filter(*filters)
                .order_by(*_focus_order(difficulty_focus), Card.due_at)
                .limit(limit)
            )
            return query.all()

    def get_any(
        self,
        deck_id: int,
        limit: int,
        now: datetime,
        exclude_ids: list[int] | None = None,
        difficulty_focus: str = FOCUS_ANY,
    ) -> list[Card]:
        with Session(self._engine) as session:
            filters = [Card.deck_id == deck_id, Card.due_at <= now]
            if exclude_ids:
                filters.append(Card.id.notin_(exclude_ids))
            priority = case((sql_is_learning(now), 0), (sql_is_seen(), 1), else_=2)
            query = (
                session.query(Card)
                .filter(*filters)
                .order_by(*_focus_order(difficulty_focus), priority, Card.due_at)
                .limit(limit)
            )
            return query.all()

    def count_stats(self, deck_id: int | None, now: datetime, user_id: str | None = None) -> dict[str, int]:
        with Session(self._engine) as session:
            query = session.query(Card)
            if user_id is not None:
                query = query.join(Deck, Card.deck_id == Deck.id).filter(Deck.user_id == user_id)
            if deck_id is not None:
                query = query.filter(Card.deck_id == deck_id)
            total = query.count()
            new_count = query.filter(sql_is_new()).count()
            learning = query.filter(sql_is_seen()).count()
            due = query.filter(Card.due_at <= now).count()
            return {"total": total, "new": new_count, "learning": learning, "due": due}

    def count_daily_goal_counted(self, deck_id: int, user_id: str, msk_date: date) -> int:
        with Session(self._engine) as session:
            deck_exists = (
                session.query(Deck.id)
                .filter(Deck.id == deck_id, Deck.user_id == user_id)
                .first()
            )
            if deck_exists is None:
                return 0
            return (
                session.query(Card.id)
                .filter(Card.deck_id == deck_id, Card.daily_goal_counted_on == msk_date)
                .count()
            )

    def mark_daily_goal_counted(self, card_id: int, user_id: str, msk_date: date) -> bool:
        with Session(self._engine) as session:
            card = (
                session.query(Card)
                .join(Deck, Card.deck_id == Deck.id)
                .filter(Card.id == card_id, Deck.user_id == user_id)
                .first()
            )
            if card is None:
                return False
            result = (
                session.query(Card)
                .filter(
                    Card.id == card_id,
                    (Card.daily_goal_counted_on.is_(None)) | (Card.daily_goal_counted_on != msk_date),
                )
                .update({Card.daily_goal_counted_on: msk_date}, synchronize_session=False)
            )
            session.commit()
            return result > 0

    def save(self, card: Card) -> None:
        with Session(self._engine) as session:
            session.merge(card)
            session.commit()

    def update_difficulty(self, card_id: int, value: int) -> bool:
        with Session(self._engine) as session:
            card = session.query(Card).filter(Card.id == card_id).first()
            if card is None:
                return False
            card.difficulty = value  # type: ignore[assignment]
            session.commit()
            return True

    def update_translation(self, card_id: int, value: str, language: str) -> bool:
        with Session(self._engine) as session:
            card = session.query(Card).filter(Card.id == card_id).first()
            if card is None:
                return False
            translations = dict(card.translations or {})
            translations[language] = value
            card.translations = translations  # type: ignore[assignment]
            session.commit()
            return True

    def delete(self, card_id: int) -> bool:
        with Session(self._engine) as session:
            card = session.query(Card).filter(Card.id == card_id).first()
            if card is None:
                return False
            session.delete(card)
            session.commit()
            return True
