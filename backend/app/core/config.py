from functools import lru_cache
import json
from typing import List, Optional

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "MindCare Mental Health Support Chatbot"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./mindcare.db"
    cors_origins: List[str] = Field(default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"])

    gemini_api_key: Optional[str] = None
    gemini_model: str = "gemini-1.5-flash"

    encryption_key: Optional[str] = None

    sentiment_model_name: str = "bhadresh-savani/distilbert-base-uncased-emotion"
    sentiment_top_k: int = 3
    enable_transformer_sentiment: bool = False
    sentiment_inference_timeout_seconds: float = 0.75

    max_context_messages: int = 6
    gemini_timeout_seconds: float = 2.5

    jwt_secret_key: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    refresh_token_expire_days: int = 7

    @field_validator("cors_origins", mode="before")
    @classmethod
    def split_cors_origins(cls, value):
        if isinstance(value, str):
            stripped = value.strip()
            if stripped.startswith("["):
                try:
                    parsed = json.loads(stripped)
                    if isinstance(parsed, list):
                        return [str(item).strip() for item in parsed if str(item).strip()]
                except json.JSONDecodeError:
                    pass
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
