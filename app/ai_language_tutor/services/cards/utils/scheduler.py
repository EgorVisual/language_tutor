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
    interval_minutes: int
    due_at: datetime


class SM2Scheduler:
    INITIAL_EASE_FACTOR = 2.5
    MIN_EASE_FACTOR = 1.3
    MIN_INTERVAL_MINUTES = 1

    def review(
        self,
        repetitions: int,
        ease_factor: float,
        interval_minutes: int,
        grade: Grade,
        now: datetime | None = None,
    ) -> ReviewOutcome:
        base = now or datetime.now(timezone.utc)
        new_repetitions, new_ease, new_interval = self._apply_grade(
            repetitions, ease_factor, interval_minutes, grade
        )
        due_at = base + timedelta(minutes=new_interval)
        return ReviewOutcome(
            repetitions=new_repetitions,
            ease_factor=new_ease,
            interval_minutes=new_interval,
            due_at=due_at,
        )

    def _apply_grade(
        self,
        repetitions: int,
        ease_factor: float,
        interval_minutes: int,
        grade: Grade,
    ) -> tuple[int, float, int]:
        if grade is Grade.AGAIN:
            new_ease = max(self.MIN_EASE_FACTOR, ease_factor - 0.70)
            return 0, new_ease, self.MIN_INTERVAL_MINUTES

        new_reps = repetitions + 1
        new_ease = self._new_ease(ease_factor, grade)
        new_interval = self._calc_interval(new_reps, interval_minutes, new_ease)
        return new_reps, new_ease, new_interval

    def _new_ease(self, ease_factor: float, grade: Grade) -> float:
        if grade is Grade.HARD:
            return max(self.MIN_EASE_FACTOR, ease_factor - 0.30)
        if grade is Grade.GOOD:
            return max(self.MIN_EASE_FACTOR, ease_factor - 0.05)
        return ease_factor + 0.15

    def _calc_interval(self, repetitions: int, interval_minutes: int, ease_factor: float) -> int:
        if repetitions == 1:
            return 1440
        if repetitions == 2:
            return 8640
        return max(self.MIN_INTERVAL_MINUTES, round(interval_minutes * ease_factor))
