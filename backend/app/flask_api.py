import os

from flask import Flask, jsonify, request
from flask_cors import CORS

from app.api.deps import get_chat_service, get_dashboard_service
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import SessionLocal, engine

settings = get_settings()


def create_app() -> Flask:
    app = Flask(__name__)
    CORS(
        app,
        resources={r"/api/*": {"origins": ["http://localhost:3000", "http://localhost:5173"]}},
        supports_credentials=True,
    )
    Base.metadata.create_all(bind=engine)

    @app.get(f"{settings.api_prefix}/health")
    def health():
        return jsonify({"status": "ok", "framework": "flask"})

    @app.post(f"{settings.api_prefix}/chat/message")
    def chat_message():
        db = SessionLocal()
        try:
            payload = request.get_json(force=True) or {}
            service = get_chat_service(db)
            response = service.process_message(
                session_id=payload.get("session_id"),
                message_text=payload.get("message", ""),
                anonymous_mode=bool(payload.get("anonymous_mode", True)),
            )
            # Flask cannot JSON serialize datetime by default; convert manually.
            response["created_at"] = response["created_at"].isoformat()
            return jsonify(response)
        finally:
            db.close()

    @app.post(f"{settings.api_prefix}/checkins")
    def submit_checkin():
        db = SessionLocal()
        try:
            payload = request.get_json(force=True) or {}
            service = get_dashboard_service(db)
            item = service.submit_checkin(
                session_id=payload["session_id"],
                feeling_text=payload["feeling_text"],
                smile_text=payload["smile_text"],
            )
            return jsonify(
                {
                    "checkin_date": item.checkin_date.isoformat(),
                    "mood_label": item.mood_label,
                    "mood_score": float(item.mood_score),
                }
            )
        finally:
            db.close()

    @app.get(f"{settings.api_prefix}/dashboard/<session_id>")
    def dashboard(session_id: str):
        db = SessionLocal()
        try:
            service = get_dashboard_service(db)
            mood_history = service.mood_history(session_id=session_id, days=30)
            completed = service.completed_exercises(session_id)
            return jsonify(
                {
                    "session_id": session_id,
                    "checkin_streak": service.checkin_streak(session_id),
                    "mood_history": [
                        {**item, "date": item["date"].isoformat()} for item in mood_history
                    ],
                    "completed_exercises": [
                        {**item, "completed_date": item["completed_date"].isoformat()} for item in completed
                    ],
                    "completion_count": len(completed),
                }
            )
        finally:
            db.close()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5001)), debug=False)

