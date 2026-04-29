from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_auth_user, get_dashboard_service, get_user_scope_id
from app.db.models import AuthUser
from app.db.session import get_db
from app.schemas.dashboard import DashboardResponse

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/me", response_model=DashboardResponse)
def get_dashboard_me(
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(get_current_auth_user),
):
    service = get_dashboard_service(db)
    scoped_id = get_user_scope_id(None, current_user)
    mood_history = service.mood_history(scoped_id, days=days)
    completed = service.completed_exercises(scoped_id)
    return DashboardResponse(
        session_id=scoped_id,
        checkin_streak=service.checkin_streak(scoped_id),
        mood_history=mood_history,
        completed_exercises=completed,
        completion_count=len(completed),
    )


@router.get("/{session_id}", response_model=DashboardResponse)
def get_dashboard(
    session_id: str,
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
):
    service = get_dashboard_service(db)
    mood_history = service.mood_history(session_id, days=days)
    completed = service.completed_exercises(session_id)
    return DashboardResponse(
        session_id=session_id,
        checkin_streak=service.checkin_streak(session_id),
        mood_history=mood_history,
        completed_exercises=completed,
        completion_count=len(completed),
    )
