from alembic import context
from sqlalchemy import create_engine

from app.core.config import get_settings
from app.core.db import Base
from app.modules.accounts import models  # noqa: F401  (registers the tables)
from app.modules.analysis import models as analysis_models  # noqa: F401
from app.modules.audit import models as audit_models  # noqa: F401
from app.modules.media import models as media_models  # noqa: F401
from app.modules.projects import models as project_models  # noqa: F401
from app.modules.reports import models as report_models  # noqa: F401
from app.modules.transcription import models as transcription_models  # noqa: F401

with create_engine(get_settings().database_url).connect() as connection:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
