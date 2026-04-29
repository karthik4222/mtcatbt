from datetime import date

from pydantic import BaseModel, Field


class DailyCheckInRequest(BaseModel):
    session_id: str | None = Field(default=None, min_length=8, max_length=64)
    feeling_text: str = Field(min_length=1, max_length=2000)
    smile_text: str = Field(min_length=1, max_length=2000)


class DailyCheckInResponse(BaseModel):
    checkin_date: date
    mood_label: str
    mood_score: float


class MoodPoint(BaseModel):
    date: date
    mood_label: str
    mood_score: float


class MoodHistoryResponse(BaseModel):
    session_id: str
    points: list[MoodPoint]
