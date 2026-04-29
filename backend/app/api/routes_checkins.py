from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_auth_user, get_current_auth_user_optional, get_dashboard_service, get_user_scope_id
from app.db.models import AuthUser
from app.db.session import get_db
from app.schemas.checkin import DailyCheckInRequest, DailyCheckInResponse, MoodHistoryResponse

router = APIRouter(prefix="/checkins", tags=["checkins"])


@router.post("", response_model=DailyCheckInResponse)
def submit_checkin(
    payload: DailyCheckInRequest,
    db: Session = Depends(get_db),
    current_user: AuthUser | None = Depends(get_current_auth_user_optional),
):
    service = get_dashboard_service(db)
    scoped_id = get_user_scope_id(payload.session_id, current_user)
    item = service.submit_checkin(
        session_id=scoped_id,
        feeling_text=payload.feeling_text,
        smile_text=payload.smile_text,
    )
    return DailyCheckInResponse(
        checkin_date=item.checkin_date,
        mood_label=item.mood_label,
        mood_score=float(item.mood_score),
    )


@router.get("/me", response_model=MoodHistoryResponse)
def get_checkin_history_me(
    days: int = Query(default=30, ge=7, le=365),
    db: Session = Depends(get_db),
    current_user: AuthUser = Depends(get_current_auth_user),
):
    service = get_dashboard_service(db)
    scoped_id = get_user_scope_id(None, current_user)
    points = service.mood_history(session_id=scoped_id, days=days)
    return MoodHistoryResponse(session_id=scoped_id, points=points)


@router.get("/{session_id}", response_model=MoodHistoryResponse)
def get_checkin_history(session_id: str, days: int = Query(default=30, ge=7, le=365), db: Session = Depends(get_db)):
    service = get_dashboard_service(db)
    points = service.mood_history(session_id=session_id, days=days)
    return MoodHistoryResponse(session_id=session_id, points=points)
