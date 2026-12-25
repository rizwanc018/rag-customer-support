from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[1] / ".env"


class Settings(BaseSettings):
    APP_ENV: Literal["development", "production"] = "development"

    ALLOWED_ORIGINS: list[str] = Field(
        default_factory=lambda: ["http://localhost:3000"],
    )

    SUPABASE_URL: AnyHttpUrl
    SUPABASE_SECRET_KEY: SecretStr

    OPENAI_API_KEY: SecretStr | None = None
    OPENAI_CHAT_MODEL: str = "gpt-6-luna"

    OPENAI_TIMEOUT_SECONDS: float = Field(
        default=15.0,
        gt=0,
    )

    OPENAI_MAX_RETRIES: int = Field(
        default=1,
        ge=0,
    )

    RAG_TIMEOUT_SECONDS: float = Field(
        default=40.0,
        gt=0,
    )

    RAG_HISTORY_MAX_MESSAGES: int = Field(
        default=10,
        gt=0,
    )

    RAG_HISTORY_MAX_TOKENS: int = Field(
        default=1500,
        gt=0,
    )

    MLFLOW_ENABLED: bool = False
    MLFLOW_TRACKING_URI: str = "http://127.0.0.1:5000"
    MLFLOW_EXPERIMENT_NAME: str = "rag-customer-support"

    RERANK_SCORE_THRESHOLD: float = -2.0

    REDIS_URL: str = "redis://localhost:6379/0"

    SEMANTIC_CACHE_ENABLED: bool = False

    SEMANTIC_CACHE_TTL_SECONDS: int = Field(
        default=3600,
        gt=0,
    )

    SEMANTIC_CACHE_DISTANCE_THRESHOLD: float = Field(
        default=0.09,
        ge=0.0,
        le=2.0,
    )

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore


settings = get_settings()
