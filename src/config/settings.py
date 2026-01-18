"""Application settings with provider-agnostic configuration."""

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram Bot
    telegram_bot_token: SecretStr
    allowed_user_ids: list[int] = []

    # Notion
    notion_api_key: SecretStr
    notion_database_id: str

    # AI Provider: "ollama" or "claude"
    ai_provider: Literal["ollama", "claude"] = "ollama"

    # Ollama settings (when ai_provider = "ollama")
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"

    # Claude settings (when ai_provider = "claude")
    anthropic_api_key: SecretStr | None = None
    claude_model: str = "claude-sonnet-4-20250514"

    # Hosting mode: "local" or "serverless"
    hosting_mode: Literal["local", "serverless"] = "local"

    # Webhook settings (for serverless)
    webhook_url: str | None = None
    webhook_secret: str | None = None

    # Scheduling
    daily_summary_hour: int = 8
    timezone: str = "UTC"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
