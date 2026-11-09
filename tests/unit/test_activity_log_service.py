from datetime import timedelta

from sqlalchemy.orm import Session
from core.time_utils import today_msk
from sqlalchemy.engine import Engine
from ai_language_tutor.domain.activity import ActivityEvent
from ai_language_tutor.services.activity.service import ActivityLogService


def test_record_card_review_creates_event(db_engine: Engine) -> None:
    service = ActivityLogService(db_engine)

    service.record_card_review("user-1", 42, "good")

    with Session(db_engine) as session:
        events = session.query(ActivityEvent).filter(ActivityEvent.user_id == "user-1").all()
        assert len(events) == 1
        assert events[0].event_type == "card_review"
        assert events[0].entity_id == "42"
        assert events[0].payload == {"grade": "good"}


def test_record_story_read_creates_event(db_engine: Engine) -> None:
    service = ActivityLogService(db_engine)

    service.record_story_read("user-1", "story-1")

    with Session(db_engine) as session:
        events = session.query(ActivityEvent).all()
        assert len(events) == 1
        assert events[0].event_type == "story_read"
        assert events[0].entity_id == "story-1"
        assert events[0].payload == {}


def test_repeated_review_is_not_deduplicated(db_engine: Engine) -> None:
    service = ActivityLogService(db_engine)

    service.record_card_review("user-1", 42, "good")
    service.record_card_review("user-1", 42, "good")

    with Session(db_engine) as session:
        assert session.query(ActivityEvent).count() == 2


def test_list_events_is_scoped_to_user(db_engine: Engine) -> None:
    service = ActivityLogService(db_engine)
    service.record_card_review("user-a", 1, "good")
    service.record_card_review("user-b", 2, "easy")

    assert [event["entity_id"] for event in service.list_events("user-a")] == ["1"]
    assert [event["entity_id"] for event in service.list_events("user-b")] == ["2"]


def test_list_events_filters_by_event_type(db_engine: Engine) -> None:
    service = ActivityLogService(db_engine)
    service.record_card_review("user-1", 1, "good")
    service.record_story_read("user-1", "s1")

    card_events = service.list_events("user-1", event_type="card_review")

    assert [event["entity_id"] for event in card_events] == ["1"]


def test_list_events_filters_by_date_range(db_engine: Engine) -> None:
    service = ActivityLogService(db_engine)
    service.record_card_review("user-1", 1, "good")

    today = today_msk()

    assert len(service.list_events("user-1", msk_date_from=today, msk_date_to=today)) == 1
    assert len(service.list_events("user-1", msk_date_from=today + timedelta(days=1))) == 0
