from datetime import datetime, timezone, timedelta

import pytest
from ai_language_tutor.services.cards.utils.scheduler import Grade, SM2Scheduler


NOW = datetime(2026, 8, 14, 12, 0, 0, tzinfo=timezone.utc)


def make_scheduler() -> SM2Scheduler:
    return SM2Scheduler()


def test_again_resets_to_1_minute() -> None:
    outcome = make_scheduler().review(
        repetitions=5,
        ease_factor=2.5,
        interval_minutes=30 * 1440,
        grade=Grade.AGAIN,
        now=NOW,
    )
    assert outcome.repetitions == 0
    assert outcome.interval_minutes == 1
    assert outcome.ease_factor == pytest.approx(1.8)
    assert outcome.due_at == NOW + timedelta(minutes=1)


def test_again_ease_never_below_floor() -> None:
    outcome = make_scheduler().review(
        repetitions=0,
        ease_factor=1.3,
        interval_minutes=0,
        grade=Grade.AGAIN,
        now=NOW,
    )
    assert outcome.ease_factor == pytest.approx(1.3)
    assert outcome.interval_minutes == 1


def test_good_first_interval_is_1_day() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.GOOD, NOW)
    assert outcome.repetitions == 1
    assert outcome.interval_minutes == 1440
    assert outcome.ease_factor == pytest.approx(2.45)


def test_good_second_interval_is_6_days() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.GOOD, NOW)
    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_minutes, Grade.GOOD, NOW)
    assert second.repetitions == 2
    assert second.interval_minutes == 8640
    assert second.ease_factor == pytest.approx(2.40)


def test_good_grows_by_ease() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.GOOD, NOW)
    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_minutes, Grade.GOOD, NOW)
    third = scheduler.review(second.repetitions, second.ease_factor, second.interval_minutes, Grade.GOOD, NOW)
    assert third.repetitions == 3
    assert third.interval_minutes == round(8640 * 2.35)
    assert third.ease_factor == pytest.approx(2.35)


def test_hard_first_interval_is_1_day() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.HARD, NOW)
    assert outcome.repetitions == 1
    assert outcome.interval_minutes == 1440
    assert outcome.ease_factor == pytest.approx(2.20)


def test_hard_grows_by_ease() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.HARD, NOW)
    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_minutes, Grade.HARD, NOW)
    third = scheduler.review(second.repetitions, second.ease_factor, second.interval_minutes, Grade.HARD, NOW)
    assert third.repetitions == 3
    assert third.interval_minutes == round(8640 * 1.60)
    assert third.ease_factor == pytest.approx(1.60)


def test_easy_first_interval_is_1_day() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.EASY, NOW)
    assert outcome.repetitions == 1
    assert outcome.interval_minutes == 1440
    assert outcome.ease_factor == pytest.approx(2.65)


def test_easy_grows_by_ease() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.EASY, NOW)
    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_minutes, Grade.EASY, NOW)
    third = scheduler.review(second.repetitions, second.ease_factor, second.interval_minutes, Grade.EASY, NOW)
    assert third.repetitions == 3
    assert third.interval_minutes == round(8640 * 2.95)
    assert third.ease_factor == pytest.approx(2.95)


def test_due_at_uses_injected_now() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.EASY, NOW)
    assert outcome.due_at == NOW + timedelta(minutes=1440)


def test_default_now_used_when_not_injected() -> None:
    scheduler = make_scheduler()
    before = datetime.now(timezone.utc)
    outcome = scheduler.review(0, 2.5, 0, Grade.GOOD)
    after = datetime.now(timezone.utc)
    assert before <= outcome.due_at <= after + timedelta(minutes=1440)
