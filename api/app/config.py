"""App configuration loaded from the repo-root .env file."""
from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# api/app/config.py -> api/app -> api -> repo root
REPO_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # The single secret the app consumes: full libpq connection URL.
    # Required — no default; startup fails fast if it is not provided.
    # POSTGRES_USER/POSTGRES_PASSWORD in .env exist only for the postgres
    # image to initialize the database, not for this app.
    postgres_url: SecretStr

    pool_open_timeout: float = 10.0

    # Comma-separated list of allowed CORS origins for the browser app
    # (SHU-153 §1: the browser calls this API directly; no BFF proxy).
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    # postgres_url is injected from the environment / .env at runtime.
    return Settings()  # pyright: ignore[reportCallIssue]
