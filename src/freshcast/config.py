"""Application configuration, loaded from environment variables.

All settings have safe local-dev defaults so the app runs with zero config.
Secrets must come from the environment and are never committed (see .env.example).
"""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_prefix="FRESHCAST_", extra="ignore"
    )

    # --- General ---
    app_name: str = "FreshCast API"
    environment: str = "local"  # local | staging | production
    log_level: str = "INFO"

    # --- Database ---
    # Defaults to a local SQLite file so the API and tests run with no services.
    # docker-compose overrides this with a PostgreSQL URL.
    database_url: str = "sqlite:///./freshcast.db"

    # --- Model artifacts ---
    model_dir: str = "./artifacts"
    model_name: str = "forecaster"

    # --- Forecasting ---
    # Quantiles the forecaster produces. p50 is the point estimate.
    quantiles: tuple[float, ...] = (0.1, 0.25, 0.5, 0.75, 0.9)

    # --- CORS (frontend dev server) ---
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
