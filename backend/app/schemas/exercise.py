from datetime import date
from typing import Optional

from pydantic import BaseModel


class ExerciseItem(BaseModel):
    slug: str
    title: str
    summary: str
    instructions: list[str]
    audio_text: Optional[str] = None


class ExerciseCompleteRequest(BaseModel):
    session_id: str | None = None
    exercise_slug: str


class ExerciseCompleteResponse(BaseModel):
    exercise_slug: str
    completed_date: date


class CompletedExercise(BaseModel):
    exercise_slug: str
    completed_date: date
