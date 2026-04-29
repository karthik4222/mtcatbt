from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.security import EncryptionService
from app.db.models import Conversation, Message, User
from app.services.crisis import detect_crisis, get_crisis_message, get_crisis_resources
from app.services.gemini_client import GeminiResponder
from app.services.mood_classifier import MoodClassifier, MoodPrediction


class ChatService:
    def __init__(
        self,
        db: Session,
        mood_classifier: MoodClassifier,
        gemini_responder: GeminiResponder,
        encryption_service: EncryptionService,
    ):
        self.db = db
        self.mood_classifier = mood_classifier
        self.gemini_responder = gemini_responder
        self.encryption_service = encryption_service
        self.settings = get_settings()

    def process_message(self, session_id: str | None, message_text: str, anonymous_mode: bool = True) -> dict:
        user = self._get_or_create_user(session_id=session_id, anonymous_mode=anonymous_mode)
        conversation = self._get_or_create_conversation(user.id)

        mood = self.mood_classifier.classify(message_text)
        self._store_message(
            conversation_id=conversation.id,
            sender="user",
            text=message_text,
            mood=mood,
            is_crisis=False,
        )

        crisis_result = detect_crisis(message_text)
        created_at = datetime.now(timezone.utc)
        if crisis_result.is_crisis:
            crisis_message = get_crisis_message()
            self._store_message(
                conversation_id=conversation.id,
                sender="bot",
                text=crisis_message,
                mood=MoodPrediction(label="stressed", score=0.99),
                is_crisis=True,
            )
            self.db.commit()
            return {
                "session_id": user.id,
                "mood_label": mood.label,
                "mood_score": mood.score,
                "reply": crisis_message,
                "is_crisis": True,
                "crisis_resources": get_crisis_resources(),
                "created_at": created_at,
            }

        context = self._get_recent_messages(conversation.id, self.settings.max_context_messages)
        bot_reply = self.gemini_responder.generate_reply(message_text, context, mood.label)
        self._store_message(
            conversation_id=conversation.id,
            sender="bot",
            text=bot_reply,
            mood=MoodPrediction(label="neutral", score=0.8),
            is_crisis=False,
        )
        self.db.commit()
        return {
            "session_id": user.id,
            "mood_label": mood.label,
            "mood_score": mood.score,
            "reply": bot_reply,
            "is_crisis": False,
            "crisis_resources": [],
            "created_at": created_at,
        }

    def get_history(self, session_id: str, limit: int = 50) -> list[dict]:
        conversation = self._get_latest_conversation(session_id)
        if not conversation:
            return []
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.asc())
            .limit(limit)
        )
        rows = self.db.execute(stmt).scalars().all()
        history = []
        for item in rows:
            history.append(
                {
                    "sender": item.sender,
                    "text": self.encryption_service.decrypt(item.encrypted_text),
                    "mood_label": item.mood_label,
                    "created_at": item.created_at,
                }
            )
        return history

    def _get_or_create_user(self, session_id: str | None, anonymous_mode: bool) -> User:
        user_id = session_id.strip() if session_id else str(uuid4())
        user = self.db.get(User, user_id)
        if user is None:
            user = User(id=user_id, is_anonymous=anonymous_mode)
            self.db.add(user)
            self.db.flush()
        return user

    def _get_or_create_conversation(self, user_id: str) -> Conversation:
        stmt = select(Conversation).where(Conversation.user_id == user_id).order_by(Conversation.id.desc()).limit(1)
        conversation = self.db.execute(stmt).scalars().first()
        if conversation is None:
            conversation = Conversation(user_id=user_id)
            self.db.add(conversation)
            self.db.flush()
        return conversation

    def _get_latest_conversation(self, user_id: str) -> Conversation | None:
        stmt = select(Conversation).where(Conversation.user_id == user_id).order_by(Conversation.id.desc()).limit(1)
        return self.db.execute(stmt).scalars().first()

    def _store_message(
        self, conversation_id: int, sender: str, text: str, mood: MoodPrediction | None = None, is_crisis: bool = False
    ) -> Message:
        encrypted = self.encryption_service.encrypt(text)
        item = Message(
            conversation_id=conversation_id,
            sender=sender,
            encrypted_text=encrypted,
            mood_label=mood.label if mood else None,
            mood_score=mood.score if mood else None,
            is_crisis=is_crisis,
        )
        self.db.add(item)
        return item

    def _get_recent_messages(self, conversation_id: int, limit: int) -> list[dict]:
        stmt = (
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        rows = list(reversed(self.db.execute(stmt).scalars().all()))
        return [
            {"sender": item.sender, "text": self.encryption_service.decrypt(item.encrypted_text), "mood_label": item.mood_label}
            for item in rows
        ]

