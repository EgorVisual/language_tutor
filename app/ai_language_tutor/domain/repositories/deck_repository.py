from typing import Any
from datetime import datetime

from sqlalchemy import func
from core.database import engine
from sqlalchemy.orm import Session
from sqlalchemy.engine import Engine

from ..models.card import Card
from ..models.deck import (
    DEFAULT_DECK_NAME as DEFAULT_DECK_NAME,
    DEFAULT_DECK_LANGUAGE as DEFAULT_DECK_LANGUAGE,
    Deck,
)


class DeckRepository:
    def __init__(self, db_engine: Engine | None = None) -> None:
        self._engine = db_engine or engine

    def _get_or_create(self, session: Session, user_id: str, name: str, language: str) -> Deck:
        deck = (
            session.query(Deck)
            .filter(Deck.user_id == user_id, Deck.name == name, Deck.language == language)
            .first()
        )
        if deck is None:
            deck = Deck(user_id=user_id, name=name, language=language)
            session.add(deck)
            session.commit()
            session.refresh(deck)
        return deck

    def get_or_create_default_for_language(self, user_id: str, language: str) -> Deck:
        with Session(self._engine) as session:
            return self._get_or_create(session, user_id, DEFAULT_DECK_NAME, language)

    def get_or_create_default(self, user_id: str) -> Deck:
        return self.get_or_create_default_for_language(user_id, DEFAULT_DECK_LANGUAGE)

    def create(self, user_id: str, name: str, language: str = DEFAULT_DECK_LANGUAGE) -> Deck:
        with Session(self._engine) as session:
            deck = Deck(user_id=user_id, name=name, language=language)
            session.add(deck)
            session.commit()
            session.refresh(deck)
            return deck

    def get_by_id(self, deck_id: int, user_id: str | None = None) -> Deck | None:
        with Session(self._engine) as session:
            query = session.query(Deck).filter(Deck.id == deck_id)
            if user_id is not None:
                query = query.filter(Deck.user_id == user_id)
            return query.first()

    def fetch_all(self, user_id: str) -> list[Deck]:
        with Session(self._engine) as session:
            decks = session.query(Deck).filter(Deck.user_id == user_id).order_by(Deck.created_at).all()
            return decks

    def fetch_with_stats(self, user_id: str, now: datetime) -> list[tuple[Deck, int, int, Any, int, int]]:
        with Session(self._engine) as session:
            result: list[tuple[Deck, int, int, Any, int, int]] = []
            for deck in session.query(Deck).filter(Deck.user_id == user_id).order_by(Deck.created_at).all():
                total = session.query(Card).filter(Card.deck_id == deck.id).count()
                due = (
                    session.query(Card)
                    .filter(Card.deck_id == deck.id, Card.due_at <= now)
                    .count()
                )
                avg_difficulty = (
                    session.query(func.avg(Card.difficulty))
                    .filter(Card.deck_id == deck.id, Card.difficulty.isnot(None))
                    .scalar()
                )
                scored = (
                    session.query(Card)
                    .filter(Card.deck_id == deck.id, Card.difficulty.isnot(None))
                    .count()
                )
                unscored = total - scored
                result.append((deck, total, due, avg_difficulty, scored, unscored))
            return result

    def set_daily_goal(self, deck_id: int, user_id: str, daily_goal: int | None) -> bool:
        with Session(self._engine) as session:
            deck = session.query(Deck).filter(Deck.id == deck_id, Deck.user_id == user_id).first()
            if deck is None:
                return False
            deck.daily_goal = daily_goal  # type: ignore[assignment]
            session.commit()
            return True

    def rename(self, deck_id: int, user_id: str, name: str) -> bool:
        with Session(self._engine) as session:
            deck = session.query(Deck).filter(Deck.id == deck_id, Deck.user_id == user_id).first()
            if deck is None:
                return False
            deck.name = name
            session.commit()
            return True

    def count_cards(self, deck_id: int) -> int:
        with Session(self._engine) as session:
            return session.query(Card).filter(Card.deck_id == deck_id).count()

    def update_language(self, deck_id: int, user_id: str, language: str) -> bool:
        with Session(self._engine) as session:
            deck = session.query(Deck).filter(Deck.id == deck_id, Deck.user_id == user_id).first()
            if deck is None:
                return False
            deck.language = language  # type: ignore[assignment]
            session.commit()
            return True

    def delete(self, deck_id: int, user_id: str) -> bool:
        with Session(self._engine) as session:
            deck = session.query(Deck).filter(Deck.id == deck_id, Deck.user_id == user_id).first()
            if deck is None:
                return False
            session.delete(deck)
            session.commit()
            return True
