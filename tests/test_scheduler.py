from datetime import datetime, timezone, timedelta

import pytest
from ai_language_tutor.cards.utils.scheduler import Grade, SM2Scheduler


NOW = datetime(2026, 8, 14, 12, 0, 0, tzinfo=timezone.utc)


def make_scheduler() -> SM2Scheduler:
    return SM2Scheduler()


def test_again_resets_repetitions_and_schedules_next_day() -> None:
    outcome = make_scheduler().review(
        repetitions=5,
        ease_factor=2.5,
        interval_days=30,
        grade=Grade.AGAIN,
        now=NOW,
    )
    assert outcome.repetitions == 0
    assert outcome.interval_days == 1
    assert outcome.ease_factor == pytest.approx(2.3)
    assert outcome.due_at == NOW + timedelta(days=1)


def test_again_ease_factor_never_below_floor() -> None:
    outcome = make_scheduler().review(
        repetitions=0,
        ease_factor=1.3,
        interval_days=0,
        grade=Grade.AGAIN,
        now=NOW,
    )
    assert outcome.ease_factor == pytest.approx(1.3)
    assert outcome.interval_days == 1


def test_good_intervals_follow_scale() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.GOOD, NOW)
    assert first.interval_days == 1

    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_days, Grade.GOOD, NOW)
    assert second.interval_days == 6

    third = scheduler.review(second.repetitions, second.ease_factor, second.interval_days, Grade.GOOD, NOW)
    assert third.interval_days == round(6 * 2.5)


def test_easy_grows_faster_and_raises_ease() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.EASY, NOW)
    assert first.interval_days == 4

    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_days, Grade.EASY, NOW)
    assert second.interval_days == 10
    assert second.ease_factor == pytest.approx(2.8)


def test_hard_grows_slowly_and_drops_ease() -> None:
    outcome = make_scheduler().review(2, 2.5, 6, Grade.HARD, NOW)
    assert outcome.interval_days == round(6 * 1.2)
    assert outcome.ease_factor == pytest.approx(2.35)


def test_hard_on_new_card_schedules_next_day() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.HARD, NOW)
    assert outcome.interval_days == 1


def test_due_at_uses_injected_now() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.EASY, NOW)
    assert outcome.due_at == NOW + timedelta(days=4)


def test_default_now_used_when_not_injected() -> None:
    scheduler = make_scheduler()
    before = datetime.now(timezone.utc)
    outcome = scheduler.review(0, 2.5, 0, Grade.GOOD)
    after = datetime.now(timezone.utc)
    assert before <= outcome.due_at <= after + timedelta(days=1)
