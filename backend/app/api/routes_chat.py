from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_chat_service, get_current_auth_user, get_current_auth_user_optional
from app.db.models import AuthUser
from app.db.session import get_db
from app.schemas.chat import ChatHistoryResponse, ChatMessageRequest, ChatMessageResponse

router = APIRouter(prefix="/chat", tags=["chat"])


@router.post("/message", response_model=ChatMessageResponse)
def send_message(
    payload: ChatMessageRequest,
    db: Session = Depends(get_db),
    current_user: AuthUser | None = Depends(get_current_auth_user_optional),
):
    service = get_chat_service(db)
    scoped_id = f"auth-{current_user.id}" if current_user is not None else payload.session_id
    data = service.process_message(
        session_id=scoped_id,
        message_text=payload.message,
        anonymous_mode=payload.anonymous_mode if current_user is None else False,
    )
    return ChatMessageResponse(**data)


@router.get("/history/me", response_model=ChatHistoryResponse)
def chat_history_me(db: Session = Depends(get_db), current_user: AuthUser = Depends(get_current_auth_user)):
    service = get_chat_service(db)
    scoped_id = f"auth-{current_user.id}"
    messages = service.get_history(scoped_id)
    return ChatHistoryResponse(session_id=scoped_id, messages=messages)


@router.get("/history/{session_id}", response_model=ChatHistoryResponse)
def chat_history(session_id: str, db: Session = Depends(get_db)):
    service = get_chat_service(db)
    messages = service.get_history(session_id)
    return ChatHistoryResponse(session_id=session_id, messages=messages)
