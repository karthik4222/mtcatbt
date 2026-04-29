from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class ChatMessageRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Anonymous session/user ID.")
    message: str = Field(min_length=1, max_length=4000)
    anonymous_mode: bool = True


class CrisisResource(BaseModel):
    name: str
    contact: str
    description: str


class ChatMessageResponse(BaseModel):
    session_id: str
    mood_label: str
    mood_score: float
    reply: str
    is_crisis: bool = False
    crisis_resources: list[CrisisResource] = Field(default_factory=list)
    created_at: datetime


class HistoryMessage(BaseModel):
    sender: str
    text: str
    mood_label: Optional[str] = None
    created_at: datetime


class ChatHistoryResponse(BaseModel):
    session_id: str
    messages: list[HistoryMessage]

