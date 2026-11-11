from datetime import date

from pydantic import BaseModel


class ChatCounters(BaseModel):
    dialogues: int
    messages: int


class CardCounters(BaseModel):
    total: int
    new: int
    learning: int
    due: int
    reviews: int


class StoryCounters(BaseModel):
    read: int


class StatisticsSummaryResponse(BaseModel):
    level: int
    total_xp: int
    current_streak: int
    freezes_available: int
    chat: ChatCounters
    cards: CardCounters
    stories: StoryCounters


class ActivityPoint(BaseModel):
    date: date
    xp: int


class ActivityChartResponse(BaseModel):
    points: list[ActivityPoint]
