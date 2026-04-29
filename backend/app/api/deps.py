from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.security import get_encryption_service
from app.db.models import AuthUser
from app.db.session import get_db
from app.services.auth_service import AuthService
from app.services.chat_service import ChatService
from app.services.dashboard_service import DashboardService
from app.services.gemini_client import get_gemini_responder
from app.services.mood_classifier import get_mood_classifier

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login", auto_error=False)


def get_chat_service(db: Session) -> ChatService:
    return ChatService(
        db=db,
        mood_classifier=get_mood_classifier(),
        gemini_responder=get_gemini_responder(),
        encryption_service=get_encryption_service(),
    )


def get_dashboard_service(db: Session) -> DashboardService:
    return DashboardService(
        db=db,
        mood_classifier=get_mood_classifier(),
        encryption_service=get_encryption_service(),
    )


def get_auth_service(db: Session) -> AuthService:
    return AuthService(db=db)


def get_current_auth_user_optional(
    db: Session = Depends(get_db), token: str | None = Depends(oauth2_scheme)
) -> AuthUser | None:
    if not token:
        return None
    service = get_auth_service(db)
    user = service.get_user_from_access_token(token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token.")
    return user


def get_current_auth_user(
    db: Session = Depends(get_db), token: str | None = Depends(oauth2_scheme)
) -> AuthUser:
    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    service = get_auth_service(db)
    user = service.get_user_from_access_token(token)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired access token.")
    return user


def get_user_scope_id(session_id: str | None, auth_user: AuthUser | None) -> str:
    if auth_user is not None:
        return f"auth-{auth_user.id}"
    if session_id and session_id.strip():
        return session_id.strip()
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="session_id is required when not authenticated.",
    )
