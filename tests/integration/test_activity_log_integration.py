from datetime import datetime, timezone
from unittest.mock import Mock

from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.engine import Engine
from ai_language_tutor.domain.card import Card
from ai_language_tutor.domain.deck import Deck
from ai_language_tutor.domain.user import User
from ai_language_tutor.domain.story import Story
from ai_language_tutor.domain.activity import ActivityEvent
from ai_language_tutor.services.cards.service import CardService
from ai_language_tutor.services.stories.service import StoryService
from ai_language_tutor.services.activity.service import ActivityLogService
from ai_language_tutor.services.gamification.service import GamificationService
from ai_language_tutor.services.cards.utils.scheduler import Grade
from ai_language_tutor.domain.repositories.card_repository import CardRepository
from ai_language_tutor.domain.repositories.story_repository import StoryRepository


def _seed_user_and_deck(db_engine: Engine, user_id: str = "user-1") -> int:
    with Session(db_engine) as session:
        session.add(User(id=user_id, email=f"{user_id}@example.com", password_hash="x"))  # noqa: S106
        session.commit()
        deck = Deck(user_id=user_id, name="Deck")
        session.add(deck)
        session.commit()
        return deck.id  # type: ignore[no-any-return]


def _seed_card(db_engine: Engine, deck_id: int) -> int:
    with Session(db_engine) as session:
        card = Card(front="alpha", back="a", deck_id=deck_id, due_at=datetime.now(timezone.utc))
        session.add(card)
        session.commit()
        return card.id  # type: ignore[no-any-return]


def test_review_card_records_card_review_event(db_engine: Engine) -> None:
    deck_id = _seed_user_and_deck(db_engine)
    card_id = _seed_card(db_engine, deck_id)

    service = CardService(
        repository=CardRepository(db_engine=db_engine),
        gamification_service=GamificationService(db_engine),
        activity_log_service=ActivityLogService(db_engine),
    )

    result = service.review_card(card_id, "user-1", Grade.GOOD)

    assert result is not None
    assert result["grade"] == "good"
    with Session(db_engine) as session:
        events = session.query(ActivityEvent).filter(ActivityEvent.user_id == "user-1").all()
        assert len(events) == 1
        assert events[0].event_type == "card_review"
        assert events[0].entity_id == str(card_id)
        assert events[0].payload == {"grade": "good"}


def test_review_card_again_is_recorded(db_engine: Engine) -> None:
    deck_id = _seed_user_and_deck(db_engine)
    card_id = _seed_card(db_engine, deck_id)

    service = CardService(
        repository=CardRepository(db_engine=db_engine),
        activity_log_service=ActivityLogService(db_engine),
    )

    result = service.review_card(card_id, "user-1", Grade.AGAIN)

    assert result is not None
    assert result["xp_gained"] == 0
    with Session(db_engine) as session:
        events = session.query(ActivityEvent).filter(ActivityEvent.user_id == "user-1").all()
        assert len(events) == 1
        assert events[0].payload == {"grade": "again"}


def test_card_review_succeeds_when_activity_log_fails(db_engine: Engine) -> None:
    deck_id = _seed_user_and_deck(db_engine)
    card_id = _seed_card(db_engine, deck_id)

    broken_engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    service = CardService(
        repository=CardRepository(db_engine=db_engine),
        activity_log_service=ActivityLogService(db_engine=broken_engine),
    )

    result = service.review_card(card_id, "user-1", Grade.AGAIN)

    assert result is not None
    assert result["grade"] == "again"
    broken_engine.dispose()


def test_complete_story_records_story_read_event(db_engine: Engine) -> None:
    deck_id = _seed_user_and_deck(db_engine)
    with Session(db_engine) as session:
        story = Story(
            deck_id=deck_id,
            title="Story",
            size="small",
            level=1,
            sentences=[],
            target_words=[],
            language="en",
            translation_language="ru",
        )
        session.add(story)
        session.commit()
        story_id = story.id

    service = StoryService(
        story_repository=StoryRepository(db_engine=db_engine),
        card_repository=Mock(),
        deck_repository=Mock(),
        preset_repository=Mock(),
        generator=Mock(),
        card_service=Mock(),
        translator=Mock(),
        gamification_service=GamificationService(db_engine),
        activity_log_service=ActivityLogService(db_engine),
    )

    result = service.complete_story(story_id, "user-1")

    assert result is not None
    with Session(db_engine) as session:
        events = session.query(ActivityEvent).filter(ActivityEvent.user_id == "user-1").all()
        assert len(events) == 1
        assert events[0].event_type == "story_read"
        assert events[0].entity_id == story_id
