from pydantic import Field, BaseModel


class DeckRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)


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


class ScoreComplexityRequest(BaseModel):
    rescore_all: bool = False
    limit: int | None = Field(default=None, ge=1, le=1000)


class ScoreComplexityResponse(BaseModel):
    scored: int
    failed: int
    total: int
    rescore_all: bool