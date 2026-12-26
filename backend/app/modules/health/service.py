from redis import Redis
from sqlalchemy import create_engine, text

from app.core.config import get_settings


def check_database() -> bool:
    try:
        engine = create_engine(get_settings().database_url, connect_args={"connect_timeout": 2})
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        engine.dispose()
        return True
    except Exception:
        return False


def check_redis() -> bool:
    try:
        client = Redis.from_url(get_settings().redis_url, socket_connect_timeout=2)
        return bool(client.ping())
    except Exception:
        return False
