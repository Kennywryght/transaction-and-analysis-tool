from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.core.db import Base
from app.modules.accounts import models  # noqa: F401  (registers the tables)
from app.modules.projects import models as project_models  # noqa: F401

with create_engine(get_settings().database_url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
