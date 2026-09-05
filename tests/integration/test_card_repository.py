from datetime import datetime, timezone, timedelta

from sqlalchemy import create_engine
from core.database import Base
from ai_language_tutor.domain.models.card import Card
from ai_language_tutor.domain.models.deck import Deck
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.domain.repositories.card_repository import CardRepository


def _now() -> datetime:
    return datetime.now(timezone.utc)


def build() -> tuple[object, CardRepository, CardService, int]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    repo = CardRepository(db_engine=engine)
    service = CardService(repository=repo)
    with engine.connect() as conn:
        deck_id = conn.execute(Deck.__table__.insert().values(name="D")).inserted_primary_key[0]
    return engine, repo, service, deck_id


def add_card(
    engine, deck_id: int, front: str, due_at: datetime,
    repetitions: int = 0, interval_minutes: int = 0,
) -> None:
    with engine.begin() as conn:
        conn.execute(
            Card.__table__.insert().values(
                front=front,
                back="back",
                deck_id=deck_id,
                due_at=due_at,
                repetitions=repetitions,
                interval_minutes=interval_minutes,
            )
        )


def test_get_any_excludes_not_due_cards() -> None:
    engine, repo, _service, deck_id = build()
    now = _now()
    add_card(engine, deck_id, "due1", now - timedelta(days=1), repetitions=1)
    add_card(engine, deck_id, "future1", now + timedelta(days=10), repetitions=1)

    result = repo.get_any(deck_id, limit=10, now=now)

    assert [c.front for c in result] == ["due1"]


def test_get_any_returns_empty_when_nothing_due() -> None:
    engine, repo, _service, deck_id = build()
    now = _now()
    add_card(engine, deck_id, "future1", now + timedelta(days=10))

    result = repo.get_any(deck_id, limit=10, now=now)

    assert result == []


def test_build_session_does_not_include_not_due_cards() -> None:
    engine, _repo, service, deck_id = build()
    now = _now()
    add_card(engine, deck_id, "due_old", now - timedelta(days=5), repetitions=1)
    add_card(engine, deck_id, "future1", now + timedelta(days=1))
    add_card(engine, deck_id, "future2", now + timedelta(days=3))
    add_card(engine, deck_id, "future3", now + timedelta(days=5))

    result = service.build_session(deck_id=deck_id, limit=20, new_pct=10, learning_pct=30)

    assert [c["front"] for c in result] == ["due_old"]
