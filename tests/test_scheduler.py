from datetime import datetime, timezone, timedelta

import pytest
from ai_language_tutor.services.cards.utils.scheduler import Grade, SM2Scheduler


NOW = datetime(2026, 8, 14, 12, 0, 0, tzinfo=timezone.utc)


def make_scheduler() -> SM2Scheduler:
    return SM2Scheduler()


def test_again_on_normal_card_enters_relearning_to_10_minutes() -> None:
    outcome = make_scheduler().review(
        repetitions=5,
        ease_factor=2.5,
        interval_minutes=30 * 1440,
        grade=Grade.AGAIN,
        now=NOW,
    )
    assert outcome.repetitions == 0
    assert outcome.interval_minutes == 10
    assert outcome.ease_factor == pytest.approx(2.3)
    assert outcome.due_at == NOW + timedelta(minutes=10)


def test_again_on_relearning_card_advances_to_1_day() -> None:
    outcome = make_scheduler().review(
        repetitions=0,
        ease_factor=2.5,
        interval_minutes=10,
        grade=Grade.AGAIN,
        now=NOW,
    )
    assert outcome.repetitions == 0
    assert outcome.interval_minutes == 1440
    assert outcome.ease_factor == pytest.approx(2.3)
    assert outcome.due_at == NOW + timedelta(minutes=1440)


def test_again_ease_factor_never_below_floor() -> None:
    outcome = make_scheduler().review(
        repetitions=0,
        ease_factor=1.3,
        interval_minutes=0,
        grade=Grade.AGAIN,
        now=NOW,
    )
    assert outcome.ease_factor == pytest.approx(1.3)
    assert outcome.interval_minutes == 1440


def test_good_intervals_follow_scale() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.GOOD, NOW)
    assert first.interval_minutes == 1440

    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_minutes, Grade.GOOD, NOW)
    assert second.interval_minutes == 8640

    third = scheduler.review(second.repetitions, second.ease_factor, second.interval_minutes, Grade.GOOD, NOW)
    assert third.interval_minutes == round(8640 * 2.5)


def test_easy_grows_faster_and_raises_ease() -> None:
    scheduler = make_scheduler()
    first = scheduler.review(0, 2.5, 0, Grade.EASY, NOW)
    assert first.interval_minutes == 5760

    second = scheduler.review(first.repetitions, first.ease_factor, first.interval_minutes, Grade.EASY, NOW)
    assert second.interval_minutes == 14400
    assert second.ease_factor == pytest.approx(2.8)


def test_hard_grows_slowly_and_drops_ease() -> None:
    outcome = make_scheduler().review(2, 2.5, 1440, Grade.HARD, NOW)
    assert outcome.interval_minutes == round(1440 * 1.2)
    assert outcome.ease_factor == pytest.approx(2.35)


def test_hard_on_new_card_schedules_next_interval() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.HARD, NOW)
    assert outcome.interval_minutes == 1


def test_due_at_uses_injected_now() -> None:
    outcome = make_scheduler().review(0, 2.5, 0, Grade.EASY, NOW)
    assert outcome.due_at == NOW + timedelta(minutes=5760)


def test_default_now_used_when_not_injected() -> None:
    scheduler = make_scheduler()
    before = datetime.now(timezone.utc)
    outcome = scheduler.review(0, 2.5, 0, Grade.GOOD)
    after = datetime.now(timezone.utc)
    assert before <= outcome.due_at <= after + timedelta(minutes=1440)


def test_non_again_grade_on_relearning_card_exits_relearning() -> None:
    outcome = make_scheduler().review(
        repetitions=0,
        ease_factor=2.3,
        interval_minutes=10,
        grade=Grade.GOOD,
        now=NOW,
    )
    assert outcome.repetitions == 1
    assert outcome.interval_minutes == 1440
    assert outcome.ease_factor == pytest.approx(2.3)


def test_hard_on_relearning_card_uses_sm2_formula() -> None:
    outcome = make_scheduler().review(
        repetitions=0,
        ease_factor=2.3,
        interval_minutes=10,
        grade=Grade.HARD,
        now=NOW,
    )
    assert outcome.repetitions == 1
    assert outcome.interval_minutes == max(1, round(10 * 1.2))
    assert outcome.ease_factor == pytest.approx(max(1.3, 2.3 - 0.15))
