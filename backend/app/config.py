"""Application configuration and logging setup."""

from functools import lru_cache
import logging
from pathlib import Path
import sys
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    """Application settings loaded from backend/.env and environment variables."""

    app_name: str = "Student Developer Discovery Platform"
    app_version: str = "1.0.0"
    environment: str = Field(default="development", alias="ENVIRONMENT")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    backend_host: str = Field(default="0.0.0.0", alias="BACKEND_HOST")
    backend_port: int = Field(default=8000, alias="BACKEND_PORT")
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173",
        alias="CORS_ORIGINS",
    )

    gemini_api_key: str = Field(default="", alias="GEMINI_API_KEY")
    gemini_model: str = Field(default="gemini-2.5-flash", alias="GEMINI_MODEL")

    github_token: str = Field(default="", alias="GITHUB_TOKEN")
    stackexchange_key: str = Field(default="", alias="STACKEXCHANGE_KEY")

    weaviate_url: str = Field(default="", alias="WEAVIATE_URL")
    weaviate_api_key: str = Field(default="", alias="WEAVIATE_API_KEY")

    embedding_model: str = Field(
        default="intfloat/multilingual-e5-small", alias="EMBEDDING_MODEL"
    )

    collection_interval_minutes: int = Field(
        default=60, alias="COLLECTION_INTERVAL_MINUTES"
    )
    enable_scheduler: bool = Field(default=True, alias="ENABLE_SCHEDULER")
    admin_api_key: str = Field(default="", alias="ADMIN_API_KEY")

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
        populate_by_name=True,
    )

    @property
    def cors_origin_list(self) -> list[str]:
        """Parse comma-separated CORS_ORIGINS into a clean list."""
        return [origin.strip().rstrip("/") for origin in self.cors_origins.split(",") if origin.strip()]

    def missing_credentials(self) -> list[str]:
        """Return names of recommended credentials that are currently unset."""
        missing: list[str] = []
        if not self.weaviate_url.strip() or not self.weaviate_api_key.strip():
            missing.append("WEAVIATE_URL / WEAVIATE_API_KEY")
        if not self.gemini_api_key.strip():
            missing.append("GEMINI_API_KEY")
        if not self.github_token.strip():
            missing.append("GITHUB_TOKEN")
        return missing


@lru_cache
def get_settings() -> Settings:
    return Settings()


def setup_logging(level: str = "INFO") -> None:
    """Configure clean stdout logging without leaking secrets."""
    log_level = getattr(logging, level.upper(), logging.INFO)
    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.setLevel(log_level)
    if root.handlers:
        root.handlers.clear()
    root.addHandler(handler)

    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


def get_logger(name: str) -> logging.Logger:
    return logging.getLogger(name)
