from datetime import datetime, timezone

from fastapi import APIRouter

from app.core.security import get_encryption_service

router = APIRouter(tags=["health"])


@router.get("/health")
def healthcheck():
    encryption = get_encryption_service()
    return {
        "status": "ok",
        "timestamp": datetime.now(timezone.utc),
        "encryption_ephemeral_key": encryption.is_ephemeral_key,
    }

