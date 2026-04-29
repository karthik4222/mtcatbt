from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_auth_service, get_current_auth_user
from app.db.models import AuthUser
from app.db.session import get_db
from app.schemas.auth import (
    AccessTokenResponse,
    AuthLoginRequest,
    AuthLogoutRequest,
    AuthRefreshRequest,
    AuthSignUpRequest,
    AuthTokenResponse,
    AuthUserResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/signup", response_model=AuthTokenResponse)
def signup(payload: AuthSignUpRequest, db: Session = Depends(get_db)):
    service = get_auth_service(db)
    data = service.signup(email=payload.email, password=payload.password)
    return AuthTokenResponse(
        access_token=data["access_token"],
        refresh_token=data["refresh_token"],
        token_type="bearer",
        user=AuthUserResponse.model_validate(data["user"]),
    )


@router.post("/login", response_model=AuthTokenResponse)
def login(payload: AuthLoginRequest, db: Session = Depends(get_db)):
    service = get_auth_service(db)
    data = service.login(email=payload.email, password=payload.password)
    return AuthTokenResponse(
        access_token=data["access_token"],
        refresh_token=data["refresh_token"],
        token_type="bearer",
        user=AuthUserResponse.model_validate(data["user"]),
    )


@router.post("/refresh", response_model=AccessTokenResponse)
def refresh_token(payload: AuthRefreshRequest, db: Session = Depends(get_db)):
    service = get_auth_service(db)
    token = service.refresh_access_token(payload.refresh_token)
    return AccessTokenResponse(access_token=token, token_type="bearer")


@router.post("/logout")
def logout(payload: AuthLogoutRequest, db: Session = Depends(get_db)):
    service = get_auth_service(db)
    service.revoke_refresh_token(payload.refresh_token)
    return {"status": "ok"}


@router.get("/me", response_model=AuthUserResponse)
def current_user(user: AuthUser = Depends(get_current_auth_user)):
    return AuthUserResponse.model_validate(user)

