from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Read from environment variables only (NFR-032)."""

    database_url: str
    redis_url: str
    app_url: str = "http://localhost:5173"
    api_url: str = "http://localhost:8000"
    secure_cookies: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
