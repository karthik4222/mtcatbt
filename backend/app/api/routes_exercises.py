from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_auth_user, get_current_auth_user_optional, get_dashboard_service, get_user_scope_id
from app.db.models import AuthUser
from app.db.session import get_db
from app.schemas.exercise import (
    CompletedExercise,
    ExerciseCompleteRequest,
    ExerciseCompleteResponse,
    ExerciseItem,
)

router = APIRouter(prefix="/exercises", tags=["exercises"])


@router.get("", response_model=list[ExerciseItem])
def list_exercises(db: Session = Depends(get_db)):
    service = get_dashboard_service(db)
    return service.list_exercises()


@router.post("/complete", response_model=ExerciseCompleteResponse)
def complete_exercise(
    payload: ExerciseCompleteRequest,
    db: Session = Depends(get_db),
    current_user: AuthUser | None = Depends(get_current_auth_user_optional),
):
    service = get_dashboard_service(db)
    scoped_id = get_user_scope_id(payload.session_id, current_user)
    completion = service.complete_exercise(scoped_id, payload.exercise_slug)
    return ExerciseCompleteResponse(exercise_slug=completion.exercise_slug, completed_date=completion.completed_date)


@router.get("/completed/me", response_model=list[CompletedExercise])
def completed_exercises_me(db: Session = Depends(get_db), current_user: AuthUser = Depends(get_current_auth_user)):
    service = get_dashboard_service(db)
    scoped_id = get_user_scope_id(None, current_user)
    return service.completed_exercises(scoped_id)


@router.get("/completed/{session_id}", response_model=list[CompletedExercise])
def completed_exercises(session_id: str, db: Session = Depends(get_db)):
    service = get_dashboard_service(db)
    return service.completed_exercises(session_id)
