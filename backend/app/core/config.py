from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Read from environment variables only (NFR-032)."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    redis_url: str
    app_url: str = "http://localhost:5173"
    api_url: str = "http://localhost:8000"
    secure_cookies: bool = True
    media_dir: str = "media"
    weasyprint_exe: str = ""  # Windows: path to the standalone weasyprint.exe
    redaction_key: str = ""  # Fernet key; encrypts the original names (NFR-028)
    run_jobs_inline: bool = False  # development without Redis only


@lru_cache
def get_settings() -> Settings:
    return Settings()
