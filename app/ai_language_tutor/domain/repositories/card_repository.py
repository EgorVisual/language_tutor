from datetime import datetime

from sqlalchemy import func, text
from core.database import Base, engine
from sqlalchemy.orm import Session
from ai_language_tutor.services.cards.utils.scheduler import SM2Scheduler

from ..models.card import Card


class CardRepository:
    def __init__(self) -> None:
        Base.metadata.create_all(bind=engine)
        with engine.connect() as conn:
            conn.execute(text("ALTER TABLE cards ADD COLUMN IF NOT EXISTS example TEXT"))
            conn.execute(text(
                "ALTER TABLE cards ADD COLUMN IF NOT EXISTS "
                "ease_factor FLOAT DEFAULT " + str(SM2Scheduler.INITIAL_EASE_FACTOR) + " NOT NULL"
            ))
            conn.execute(text(
                "ALTER TABLE cards ADD COLUMN IF NOT EXISTS "
                "interval_minutes INTEGER DEFAULT 0 NOT NULL"
            ))
            conn.execute(text(
                "DO $$ "
                "DECLARE col_exists boolean; "
                "BEGIN "
                "SELECT EXISTS (SELECT 1 FROM information_schema.columns "
                "WHERE table_name = 'cards' AND column_name = 'interval_days') "
                "INTO col_exists; "
                "IF col_exists THEN "
                "EXECUTE 'UPDATE cards SET interval_minutes = interval_days * 1440 "
                "WHERE interval_days > 0 AND interval_minutes = 0'; "
                "EXECUTE 'ALTER TABLE cards DROP COLUMN interval_days'; "
                "END IF; "
                "END $$;"
            ))
            conn.execute(text(
                "ALTER TABLE cards ADD COLUMN IF NOT EXISTS "
                "repetitions INTEGER DEFAULT 0 NOT NULL"
            ))
            conn.execute(text(
                "ALTER TABLE cards ADD COLUMN IF NOT EXISTS "
                "due_at TIMESTAMPTZ DEFAULT now() NOT NULL"
            ))
            conn.execute(text("ALTER TABLE cards ADD COLUMN IF NOT EXISTS deck_id INTEGER"))
            conn.execute(text("ALTER TABLE cards ADD COLUMN IF NOT EXISTS transcription TEXT"))
            conn.execute(text("ALTER TABLE cards DROP CONSTRAINT IF EXISTS cards_front_key"))
            conn.commit()

    def create(
        self,
        front: str,
        back: str,
        deck_id: int,
        example: str | None = None,
        transcription: str | None = None,
    ) -> Card:
        with Session(engine) as session:
            card = Card(front=front, back=back, example=example, deck_id=deck_id, transcription=transcription)
            session.add(card)
            session.commit()
            session.refresh(card)
            return card

    def get_by_front(self, front: str, deck_id: int) -> Card | None:
        with Session(engine) as session:
            return (
                session.query(Card)
                .filter(Card.deck_id == deck_id, func.lower(Card.front) == front.lower())
                .first()
            )

    def get_by_id(self, card_id: int) -> Card | None:
        with Session(engine) as session:
            return session.query(Card).filter(Card.id == card_id).first()

    def fetch_all(self, deck_id: int | None = None) -> list[Card]:
        with Session(engine) as session:
            query = session.query(Card).order_by(Card.due_at.asc())
            if deck_id is not None:
                query = query.filter(Card.deck_id == deck_id)
            cards = query.all()
            return cards  # type: ignore[no-any-return]

    def get_due(self, deck_id: int, limit: int, now: datetime) -> list[Card]:
        with Session(engine) as session:
            cards = (
                session.query(Card)
                .filter(Card.deck_id == deck_id, Card.due_at <= now)
                .order_by(Card.due_at)
                .limit(limit)
                .all()
            )
            return cards  # type: ignore[no-any-return]

    def count_stats(self, deck_id: int | None, now: datetime) -> dict[str, int]:
        with Session(engine) as session:
            query = session.query(Card)
            if deck_id is not None:
                query = query.filter(Card.deck_id == deck_id)
            total = query.count()
            new_count = query.filter(Card.repetitions == 0, Card.interval_minutes == 0).count()
            learning = query.filter(Card.repetitions == 0, Card.interval_minutes > 0).count()
            due = query.filter(Card.due_at <= now).count()
            return {"total": total, "new": new_count, "learning": learning, "due": due}

    def save(self, card: Card) -> None:
        with Session(engine) as session:
            session.merge(card)
            session.commit()

    def delete(self, card_id: int) -> bool:
        with Session(engine) as session:
            card = session.query(Card).filter(Card.id == card_id).first()
            if card is None:
                return False
            session.delete(card)
            session.commit()
            return True
