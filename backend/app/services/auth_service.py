from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.auth import (
    create_access_token,
    create_refresh_token,
    hash_password,
    parse_token_payload,
    verify_password,
)
from app.db.models import AuthUser, RefreshToken


class AuthService:
    def __init__(self, db: Session):
        self.db = db

    def signup(self, email: str, password: str) -> dict:
        normalized_email = email.lower().strip()
        existing = self.db.execute(select(AuthUser).where(AuthUser.email == normalized_email)).scalars().first()
        if existing:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

        user = AuthUser(email=normalized_email, password_hash=hash_password(password))
        self.db.add(user)
        self.db.flush()

        tokens = self._issue_tokens(user)
        self.db.commit()
        return tokens

    def login(self, email: str, password: str) -> dict:
        normalized_email = email.lower().strip()
        user = self.db.execute(select(AuthUser).where(AuthUser.email == normalized_email)).scalars().first()
        if user is None or not verify_password(password, user.password_hash):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")
        if not user.is_active:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled.")

        user.last_login_at = datetime.now(timezone.utc)
        tokens = self._issue_tokens(user)
        self.db.commit()
        return tokens

    def refresh_access_token(self, refresh_token: str) -> str:
        payload = parse_token_payload(refresh_token, expected_type="refresh")
        if payload is None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

        user_id = payload.get("sub")
        token_id = payload.get("jti")
        if not user_id or not token_id:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.")

        stmt = select(RefreshToken).where(
            and_(
                RefreshToken.token_id == str(token_id),
                RefreshToken.user_id == int(user_id),
            )
        )
        db_token = self.db.execute(stmt).scalars().first()
        if db_token is None or db_token.revoked_at is not None:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is revoked.")
        expires_at = db_token.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at < datetime.now(timezone.utc):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token has expired.")

        return create_access_token(str(user_id))

    def revoke_refresh_token(self, refresh_token: str) -> None:
        payload = parse_token_payload(refresh_token, expected_type="refresh")
        if payload is None:
            return
        token_id = payload.get("jti")
        if not token_id:
            return
        token = self.db.execute(select(RefreshToken).where(RefreshToken.token_id == str(token_id))).scalars().first()
        if token is not None and token.revoked_at is None:
            token.revoked_at = datetime.now(timezone.utc)
            self.db.commit()

    def get_user_from_access_token(self, access_token: str) -> AuthUser | None:
        payload = parse_token_payload(access_token, expected_type="access")
        if payload is None:
            return None
        user_id = payload.get("sub")
        if not user_id:
            return None
        user = self.db.get(AuthUser, int(user_id))
        if user is None or not user.is_active:
            return None
        return user

    def _issue_tokens(self, user: AuthUser) -> dict:
        access_token = create_access_token(str(user.id))
        refresh_token, token_id, expires_at = create_refresh_token(str(user.id))
        token_row = RefreshToken(
            user_id=user.id,
            token_id=token_id,
            expires_at=expires_at,
        )
        self.db.add(token_row)
        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "user": user,
        }
