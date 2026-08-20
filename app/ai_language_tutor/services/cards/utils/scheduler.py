from enum import StrEnum
from datetime import datetime, timezone, timedelta
from dataclasses import dataclass


class Grade(StrEnum):
    AGAIN = "again"
    HARD = "hard"
    GOOD = "good"
    EASY = "easy"


@dataclass(frozen=True)
class ReviewOutcome:
    repetitions: int
    ease_factor: float
    interval_days: int
    due_at: datetime


class SM2Scheduler:
    INITIAL_EASE_FACTOR = 2.5
    MIN_EASE_FACTOR = 1.3

    def review(
        self,
        repetitions: int,
        ease_factor: float,
        interval_days: int,
        grade: Grade,
        now: datetime | None = None,
    ) -> ReviewOutcome:
        base = now or datetime.now(timezone.utc)
        new_repetitions, new_ease, new_interval = self._apply_grade(
            repetitions, ease_factor, interval_days, grade
        )
        due_at = base + timedelta(days=new_interval)
        return ReviewOutcome(
            repetitions=new_repetitions,
            ease_factor=new_ease,
            interval_days=new_interval,
            due_at=due_at,
        )

    def _apply_grade(
        self,
        repetitions: int,
        ease_factor: float,
        interval_days: int,
        grade: Grade,
    ) -> tuple[int, float, int]:
        if grade is Grade.AGAIN:
            return 0, max(self.MIN_EASE_FACTOR, ease_factor - 0.2), 1
        if grade is Grade.HARD:
            new_reps = repetitions + 1
            new_ease = max(self.MIN_EASE_FACTOR, ease_factor - 0.15)
            new_interval = max(1, round(interval_days * 1.2))
            return new_reps, new_ease, new_interval
        if grade is Grade.GOOD:
            new_reps = repetitions + 1
            new_interval = self._good_interval(new_reps, interval_days, ease_factor)
            return new_reps, ease_factor, new_interval

        new_reps = repetitions + 1
        new_ease = ease_factor + 0.15
        new_interval = self._easy_interval(new_reps, interval_days, ease_factor)
        return new_reps, new_ease, new_interval

    def _good_interval(self, repetitions: int, interval_days: int, ease_factor: float) -> int:
        if repetitions == 1:
            return 1
        if repetitions == 2:
            return 6
        return max(interval_days + 1, round(interval_days * ease_factor))

    def _easy_interval(self, repetitions: int, interval_days: int, ease_factor: float) -> int:
        if repetitions == 1:
            return 4
        if repetitions == 2:
            return 10
        return max(interval_days + 1, round(interval_days * ease_factor * 1.3))
