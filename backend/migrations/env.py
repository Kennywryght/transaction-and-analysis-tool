from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings

# target_metadata is added with the first tables (increment 2).
with create_engine(get_settings().database_url).connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
