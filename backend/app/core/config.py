from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Read from environment variables only (NFR-032)."""

    database_url: str
    redis_url: str


@lru_cache
def get_settings() -> Settings:
    return Settings()
