from typing import Any

from pydantic import BaseModel


class ExerciseTaskResponse(BaseModel):
    task_id: str
    type: str
    prompt: str | None = None
    options: list[str] | None = None
    card_ids: list[int] | None = None
    pairs: list[dict[str, str]] | None = None


class ExerciseSessionResponse(BaseModel):
    session_id: str
    tasks: list[ExerciseTaskResponse]


class ExerciseSubmitRequest(BaseModel):
    task_id: str
    answer: str | list[dict[str, str]]


class ExerciseSubmitResponse(BaseModel):
    correct: bool
    correct_answer: Any = None
    verdict: str | None = None
    hint: str | None = None
    errors: list[str] | None = None
    rule: str | None = None
    natural_variant: str | None = None


class ExerciseCompleteResponse(BaseModel):
    xp_gained: int


class ExerciseAvailabilityResponse(BaseModel):
    sentence_grading_enabled: bool
    sentence_grading_available: bool
