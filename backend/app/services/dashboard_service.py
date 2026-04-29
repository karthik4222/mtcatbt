from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from app.core.security import EncryptionService
from app.db.models import Conversation, DailyCheckIn, ExerciseCompletion, Message, User
from app.services.exercises import EXERCISES
from app.services.mood_classifier import MoodClassifier

MOOD_TO_SCORE = {
    "sad": 0.2,
    "angry": 0.3,
    "stressed": 0.4,
    "anxious": 0.45,
    "neutral": 0.6,
    "happy": 0.85,
}


class DashboardService:
    def __init__(self, db: Session, mood_classifier: MoodClassifier, encryption_service: EncryptionService):
        self.db = db
        self.mood_classifier = mood_classifier
        self.encryption_service = encryption_service

    def submit_checkin(self, session_id: str, feeling_text: str, smile_text: str) -> DailyCheckIn:
        user = self._get_or_create_user(session_id)
        today = datetime.now(timezone.utc).date()
        mood = self.mood_classifier.classify(feeling_text)

        stmt = select(DailyCheckIn).where(
            and_(DailyCheckIn.user_id == user.id, DailyCheckIn.checkin_date == today)
        )
        checkin = self.db.execute(stmt).scalars().first()
        if checkin is None:
            checkin = DailyCheckIn(
                user_id=user.id,
                checkin_date=today,
                feeling_encrypted=self.encryption_service.encrypt(feeling_text),
                smile_encrypted=self.encryption_service.encrypt(smile_text),
                mood_label=mood.label,
                mood_score=float(mood.score),
            )
            self.db.add(checkin)
        else:
            checkin.feeling_encrypted = self.encryption_service.encrypt(feeling_text)
            checkin.smile_encrypted = self.encryption_service.encrypt(smile_text)
            checkin.mood_label = mood.label
            checkin.mood_score = float(mood.score)
        self.db.commit()
        self.db.refresh(checkin)
        return checkin

    def mood_history(self, session_id: str, days: int = 30) -> list[dict]:
        user = self._get_or_create_user(session_id)
        from_date = datetime.now(timezone.utc).date() - timedelta(days=days)

        checkin_stmt = (
            select(DailyCheckIn)
            .where(and_(DailyCheckIn.user_id == user.id, DailyCheckIn.checkin_date >= from_date))
            .order_by(DailyCheckIn.checkin_date.asc())
        )
        points = [
            {
                "date": row.checkin_date,
                "mood_label": row.mood_label,
                "mood_score": float(row.mood_score),
            }
            for row in self.db.execute(checkin_stmt).scalars().all()
        ]
        if points:
            return points

        # Fallback to user message mood labels when no check-ins exist.
        msg_stmt = (
            select(Message)
            .join(Conversation, Conversation.id == Message.conversation_id)
            .where(
                and_(
                    Conversation.user_id == user.id,
                    Message.mood_label.is_not(None),
                    Message.sender == "user",
                    Message.created_at >= datetime.combine(from_date, datetime.min.time(), tzinfo=timezone.utc),
                )
            )
            .order_by(Message.created_at.asc())
            .limit(days)
        )
        rows = self.db.execute(msg_stmt).scalars().all()
        result = []
        for row in rows:
            result.append(
                {
                    "date": row.created_at.date(),
                    "mood_label": row.mood_label or "neutral",
                    "mood_score": float(row.mood_score or MOOD_TO_SCORE.get(row.mood_label or "neutral", 0.6)),
                }
            )
        return result

    def checkin_streak(self, session_id: str) -> int:
        user = self._get_or_create_user(session_id)
        stmt = select(DailyCheckIn.checkin_date).where(DailyCheckIn.user_id == user.id).order_by(
            DailyCheckIn.checkin_date.desc()
        )
        dates = self.db.execute(stmt).scalars().all()
        if not dates:
            return 0
        streak = 0
        expected = datetime.now(timezone.utc).date()
        for d in dates:
            if d == expected:
                streak += 1
                expected = expected - timedelta(days=1)
                continue
            if d == expected - timedelta(days=1) and streak == 0:
                streak += 1
                expected = d - timedelta(days=1)
                continue
            break
        return streak

    def list_exercises(self) -> list[dict]:
        return EXERCISES

    def complete_exercise(self, session_id: str, exercise_slug: str) -> ExerciseCompletion:
        user = self._get_or_create_user(session_id)
        today = datetime.now(timezone.utc).date()

        stmt = select(ExerciseCompletion).where(
            and_(
                ExerciseCompletion.user_id == user.id,
                ExerciseCompletion.exercise_slug == exercise_slug,
                ExerciseCompletion.completed_date == today,
            )
        )
        completion = self.db.execute(stmt).scalars().first()
        if completion is None:
            completion = ExerciseCompletion(user_id=user.id, exercise_slug=exercise_slug, completed_date=today)
            self.db.add(completion)
            self.db.commit()
            self.db.refresh(completion)
        return completion

    def completed_exercises(self, session_id: str) -> list[dict]:
        user = self._get_or_create_user(session_id)
        stmt = (
            select(ExerciseCompletion)
            .where(ExerciseCompletion.user_id == user.id)
            .order_by(ExerciseCompletion.completed_date.desc())
        )
        rows = self.db.execute(stmt).scalars().all()
        return [{"exercise_slug": row.exercise_slug, "completed_date": row.completed_date} for row in rows]

    def _get_or_create_user(self, session_id: str) -> User:
        user = self.db.get(User, session_id)
        if user is None:
            user = User(id=session_id, is_anonymous=True)
            self.db.add(user)
            self.db.flush()
        return user
