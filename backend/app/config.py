from functools import lru_cache
from typing import Dict, List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    app_name: str = "InterviewPro AI"
    environment: str = "development"
    debug: bool = True

    secret_key: str = "dev-insecure-secret-change-in-production-32bytes"
    access_token_expire_minutes: int = 120
    algorithm: str = "HS256"

    database_url: str = "sqlite:///./interviewpro_dev.db"

    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    ai_timeout_seconds: int = 25
    ai_rate_limit_per_minute: int = 30
    max_resume_size_mb: int = 5

    rubric_weights: Dict[str, float] = {
        "technical_correctness": 0.35,
        "conceptual_understanding": 0.25,
        "relevance": 0.15,
        "explanation_clarity": 0.15,
        "completeness": 0.10,
    }

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origin_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
