from datetime import date

from pydantic import Field, BaseModel


class DailyGoalState(BaseModel):
    goal: int | None
    xp_today: int
    reached: bool
    msk_date: date


class GamificationSummary(BaseModel):
    total_xp: int
    level: int
    current_streak: int
    freezes_available: int
    daily_goal: DailyGoalState


class DailyGoalUpdateRequest(BaseModel):
    daily_goal: int | None = Field(default=None, ge=1, le=500)


class StoryCompleteResponse(BaseModel):
    story_id: str
    xp_gained: int
