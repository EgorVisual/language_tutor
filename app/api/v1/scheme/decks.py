from typing import Literal
from datetime import date

from pydantic import Field, BaseModel


class DeckRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)


class DailyGoalRequest(BaseModel):
    daily_goal: int | None = Field(default=None, ge=1, le=500)


class DailyGoalResponse(BaseModel):
    deck_id: int
    daily_goal: int | None
    reviewed: int
    reached: bool
    msk_date: date


class ApkgImportResponse(BaseModel):
    deck_id: int
    deck_name: str
    imported: int
    failed: int
    duplicate_skipped: int
    total_attempted: int
    total_notes: int
    success_rate: float
    processing_time_seconds: float
    cards_per_second: float
    errors: list[str]
    has_more_errors: bool
    error_count: int


class TxtImportResponse(BaseModel):
    deck_id: int
    deck_name: str
    imported: int
    failed: int
    duplicate_skipped: int
    total_attempted: int
    success_rate: float
    processing_time_seconds: float
    cards_per_second: float
    errors: list[str]
    has_more_errors: bool
    error_count: int


class ProcessDeckRequest(BaseModel):
    operations: list[Literal["score", "translate"]] = Field(min_length=1)
    overwrite_all: bool = False
    limit: int | None = Field(default=None, ge=1, le=1000)


class ProcessDeckResponse(BaseModel):
    scored: int
    translated: int
    failed: int
    total: int
    overwrite_all: bool