from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_auth import router as auth_router
from app.api.routes_chat import router as chat_router
from app.api.routes_checkins import router as checkin_router
from app.api.routes_dashboard import router as dashboard_router
from app.api.routes_exercises import router as exercise_router
from app.api.routes_health import router as health_router
from app.core.config import get_settings
from app.db.base import Base
from app.db.session import engine

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Mental health support chatbot API with mood tracking and guided exercises.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup() -> None:
    Base.metadata.create_all(bind=engine)


app.include_router(health_router, prefix=settings.api_prefix)
app.include_router(auth_router, prefix=settings.api_prefix)
app.include_router(chat_router, prefix=settings.api_prefix)
app.include_router(checkin_router, prefix=settings.api_prefix)
app.include_router(exercise_router, prefix=settings.api_prefix)
app.include_router(dashboard_router, prefix=settings.api_prefix)
