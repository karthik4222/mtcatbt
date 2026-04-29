from pydantic import BaseModel

from app.schemas.checkin import MoodPoint
from app.schemas.exercise import CompletedExercise


class DashboardResponse(BaseModel):
    session_id: str
    checkin_streak: int
    mood_history: list[MoodPoint]
    completed_exercises: list[CompletedExercise]
    completion_count: int

