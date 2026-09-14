from typing import Any
from datetime import datetime

from sqlalchemy import func
from core.database import engine
from sqlalchemy.orm import Session

from ..models.card import Card
from ..models.deck import Deck


DEFAULT_DECK_NAME = "General"


class DeckRepository:
    def _get_or_create(self, session: Session, name: str) -> Deck:
        deck = session.query(Deck).filter(Deck.name == name).first()
        if deck is None:
            deck = Deck(name=name)
            session.add(deck)
            session.commit()
        return deck

    def get_or_create_default(self) -> Deck:
        with Session(engine) as session:
            return self._get_or_create(session, DEFAULT_DECK_NAME)

    def create(self, name: str) -> Deck:
        with Session(engine) as session:
            deck = Deck(name=name)
            session.add(deck)
            session.commit()
            session.refresh(deck)
            return deck

    def get_by_id(self, deck_id: int) -> Deck | None:
        with Session(engine) as session:
            return session.query(Deck).filter(Deck.id == deck_id).first()

    def fetch_all(self) -> list[Deck]:
        with Session(engine) as session:
            decks = session.query(Deck).order_by(Deck.created_at).all()
            return decks  # type: ignore[no-any-return]

    def fetch_with_stats(self, now: datetime) -> list[tuple[Deck, int, int, Any, int, int]]:
        with Session(engine) as session:
            result: list[tuple[Deck, int, int, Any, int, int]] = []
            for deck in session.query(Deck).order_by(Deck.created_at).all():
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

    def rename(self, deck_id: int, name: str) -> bool:
        with Session(engine) as session:
            deck = session.query(Deck).filter(Deck.id == deck_id).first()
            if deck is None:
                return False
            deck.name = name
            session.commit()
            return True

    def delete(self, deck_id: int) -> bool:
        with Session(engine) as session:
            deck = session.query(Deck).filter(Deck.id == deck_id).first()
            if deck is None:
                return False
            session.delete(deck)
            session.commit()
            return True
