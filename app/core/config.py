"""Конфігурація застосунку (pydantic-settings).

Усі значення читаються з `.env` або змінних оточення. Жоден інший модуль не звертається
до `os.environ` напряму — лише через `get_settings()`.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Telegram
    bot_token: str = ""

    # OpenAI
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    # Сховище: "sheets" (за замовчуванням) або "postgres".
    # Це єдиний перемикач, який змінює реалізацію репозиторіїв (див. app/container.py).
    storage_backend: str = "sheets"

    # Google Sheets
    google_credentials_file: str = "credentials.json"

    # PostgreSQL (використовується лише за storage_backend=postgres)
    database_url: str = "postgresql+psycopg://reorder:reorder@localhost:5432/reorderradar"

    # Multi-tenant
    tenants_config_file: str = "tenants.yaml"

    # Бізнес-логіка
    overdue_factor: float = 1.5
    default_timezone: str = "Europe/Kyiv"

    # Деплой бота
    use_webhook: bool = False
    webhook_base_url: str = ""
    webhook_secret: str = "change-me"

    @property
    def openai_enabled(self) -> bool:
        return bool(self.openai_api_key.strip())

    @property
    def use_postgres(self) -> bool:
        return self.storage_backend.strip().lower() == "postgres"


@lru_cache
def get_settings() -> Settings:
    """Кешований singleton налаштувань."""
    return Settings()
