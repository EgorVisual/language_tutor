from datetime import datetime, timezone, timedelta
from unittest.mock import Mock

from sqlalchemy import Engine, create_engine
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
    deck_repo = Mock()
    deck_repo.get_by_id.return_value = Mock(id=1)
    service = CardService(repository=repo, deck_repository=deck_repo)
    with engine.connect() as conn:
        deck_id = conn.execute(Deck.__table__.insert().values(name="D")).inserted_primary_key[0]
    return engine, repo, service, deck_id


def add_card(
    engine, deck_id: int, front: str, due_at: datetime,
    repetitions: int = 0, interval_minutes: int = 0, difficulty: int | None = None,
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
                difficulty=difficulty,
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

    result = service.build_session(deck_id=deck_id, user_id="u1", limit=20, new_pct=10, learning_pct=30)

    assert [c["front"] for c in result] == ["due_old"]


def add_difficulty_set(engine, deck_id: int, now: datetime, repetitions: int, interval_minutes: int) -> None:
    add_card(engine, deck_id, "easy", now - timedelta(days=1), repetitions=repetitions,
             interval_minutes=interval_minutes, difficulty=2)
    add_card(engine, deck_id, "hard", now - timedelta(days=1), repetitions=repetitions,
             interval_minutes=interval_minutes, difficulty=9)
    add_card(engine, deck_id, "medium", now - timedelta(days=1), repetitions=repetitions,
             interval_minutes=interval_minutes, difficulty=5)


def test_get_due_new_default_focus_keeps_due_order() -> None:
    engine, repo, _service, deck_id = build()
    now = _now()
    add_card(engine, deck_id, "first", now - timedelta(days=3), difficulty=2)
    add_card(engine, deck_id, "second", now - timedelta(days=1), difficulty=9)

    result = repo.get_due_new(deck_id, limit=10, now=now)

    assert [c.front for c in result] == ["first", "second"]


def test_get_due_new_orders_by_difficulty_focus() -> None:
    engine, repo, _service, deck_id = build()
    now = _now()
    add_difficulty_set(engine, deck_id, now, repetitions=0, interval_minutes=0)

    result = repo.get_due_new(deck_id, limit=10, now=now, difficulty_focus="hard")

    assert [c.front for c in result] == ["hard", "medium", "easy"]


def test_get_due_learning_orders_by_difficulty_focus() -> None:
    engine, repo, _service, deck_id = build()
    now = _now()
    add_difficulty_set(engine, deck_id, now, repetitions=0, interval_minutes=10)

    result = repo.get_due_learning(deck_id, limit=10, now=now, difficulty_focus="low")

    assert [c.front for c in result] == ["easy", "medium", "hard"]


def test_get_due_review_orders_by_difficulty_focus() -> None:
    engine, repo, _service, deck_id = build()
    now = _now()
    add_difficulty_set(engine, deck_id, now, repetitions=2, interval_minutes=100)

    result = repo.get_due_review(deck_id, limit=10, now=now, difficulty_focus="hard")

    assert [c.front for c in result] == ["hard", "medium", "easy"]


def test_get_any_orders_by_difficulty_focus() -> None:
    engine, repo, _service, deck_id = build()
    now = _now()
    add_difficulty_set(engine, deck_id, now, repetitions=2, interval_minutes=100)

    result = repo.get_any(deck_id, limit=10, now=now, difficulty_focus="medium")

    assert [c.front for c in result] == ["medium", "easy", "hard"]


def test_build_session_difficulty_focus_reorders_and_keeps_unscored_last() -> None:
    engine, _repo, service, deck_id = build()
    now = _now()
    add_card(engine, deck_id, "easy", now - timedelta(days=1), repetitions=2, difficulty=2)
    add_card(engine, deck_id, "hard", now - timedelta(days=1), repetitions=2, difficulty=9)
    add_card(engine, deck_id, "unscored", now - timedelta(days=1), repetitions=2)

    result = service.build_session(
        deck_id=deck_id, user_id="u1", limit=3, new_pct=0, learning_pct=0, difficulty_focus="hard"
    )

    assert [c["front"] for c in result] == ["hard", "easy", "unscored"]


def test_build_session_all_difficulty_focuses_smoke() -> None:
    engine, _repo, service, deck_id = build()
    now = _now()
    add_card(engine, deck_id, "hard", now - timedelta(days=4), repetitions=2,
             interval_minutes=100, difficulty=9)
    add_card(engine, deck_id, "medium", now - timedelta(days=3), repetitions=2,
             interval_minutes=100, difficulty=5)
    add_card(engine, deck_id, "low", now - timedelta(days=2), repetitions=2,
             interval_minutes=100, difficulty=2)
    add_card(engine, deck_id, "unscored", now - timedelta(days=1), repetitions=2,
             interval_minutes=100)

    def session(focus: str) -> list[str]:
        result = service.build_session(
            deck_id=deck_id, user_id="u1", limit=4, new_pct=0, learning_pct=0, difficulty_focus=focus
        )
        return [c["front"] for c in result]

    assert session("any") == ["hard", "medium", "low", "unscored"]
    assert session("hard") == ["hard", "medium", "low", "unscored"]
    assert session("medium") == ["medium", "low", "unscored", "hard"]
    assert session("low") == ["low", "unscored", "medium", "hard"]


def _build_user_deck(user_id: str = "u1") -> tuple[object, CardRepository, int]:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    repo = CardRepository(db_engine=engine)
    with engine.begin() as conn:
        deck_id = conn.execute(
            Deck.__table__.insert().values(name="D", user_id=user_id)
        ).inserted_primary_key[0]
    return engine, repo, deck_id


def _add_card_returning_id(engine: Engine, deck_id: int, front: str) -> int:
    with engine.begin() as conn:
        return conn.execute(
            Card.__table__.insert().values(front=front, back="back", deck_id=deck_id, due_at=_now())
        ).inserted_primary_key[0]


def test_mark_daily_goal_counted_is_idempotent_within_day() -> None:
    engine, repo, deck_id = _build_user_deck()
    card_id = _add_card_returning_id(engine, deck_id, "word")
    day = _now().date()

    first = repo.mark_daily_goal_counted(card_id, "u1", day)
    second = repo.mark_daily_goal_counted(card_id, "u1", day)

    assert first is True
    assert second is False
    assert repo.count_daily_goal_counted(deck_id, "u1", day) == 1


def test_mark_daily_goal_counted_resets_on_new_day() -> None:
    from datetime import date

    engine, repo, deck_id = _build_user_deck()
    card_id = _add_card_returning_id(engine, deck_id, "word")
    day1 = date(2026, 1, 1)
    day2 = date(2026, 1, 2)

    assert repo.mark_daily_goal_counted(card_id, "u1", day1) is True
    assert repo.mark_daily_goal_counted(card_id, "u1", day2) is True
    assert repo.count_daily_goal_counted(deck_id, "u1", day1) == 0
    assert repo.count_daily_goal_counted(deck_id, "u1", day2) == 1


def test_count_daily_goal_counted_isolates_by_user() -> None:
    engine, repo, deck_id = _build_user_deck(user_id="u1")
    card_id = _add_card_returning_id(engine, deck_id, "word")
    day = _now().date()
    repo.mark_daily_goal_counted(card_id, "u1", day)

    assert repo.count_daily_goal_counted(deck_id, "other-user", day) == 0
    assert repo.count_daily_goal_counted(deck_id, "u1", day) == 1


def test_mark_daily_goal_counted_rejects_foreign_card() -> None:
    engine, repo, deck_id = _build_user_deck(user_id="u1")
    card_id = _add_card_returning_id(engine, deck_id, "word")
    day = _now().date()

    assert repo.mark_daily_goal_counted(card_id, "other-user", day) is False
    assert repo.count_daily_goal_counted(deck_id, "u1", day) == 0
