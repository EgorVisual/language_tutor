from typing import Literal
from datetime import date

from pydantic import Field, BaseModel
from ai_language_tutor.languages.registry import DEFAULT_LEARNING_LANGUAGE
from ai_language_tutor.languages.validation import LanguageCodeMixin


class DeckRequest(LanguageCodeMixin):
    name: str = Field(min_length=1, max_length=100)
    language: str = DEFAULT_LEARNING_LANGUAGE


class DeckLanguageRequest(LanguageCodeMixin):
    language: str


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


ExportField = Literal["front", "back", "example", "transcription", "part_of_speech", "translation", "difficulty"]

DEFAULT_EXPORT_FIELDS: list[ExportField] = [
    "front",
    "back",
    "example",
    "transcription",
    "part_of_speech",
    "translation",
]


def _default_export_fields() -> list[ExportField]:
    return list(DEFAULT_EXPORT_FIELDS)


class DeckExportRequest(BaseModel):
    fields: list[ExportField] = Field(default_factory=_default_export_fields)


class DeckImportResponse(BaseModel):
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
