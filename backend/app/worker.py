"""celery -A app.worker worker --pool=solo   (the pool option is for Windows)"""

import uuid

from celery import Celery, Task
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_engine
from app.modules.accounts import models as account_models  # noqa: F401
from app.modules.media import models as media_models  # noqa: F401
from app.modules.projects import models as project_models  # noqa: F401
from app.modules.transcription import service
from app.modules.transcription.provider import TemporaryProviderError

celery = Celery("tat", broker=get_settings().redis_url)
celery.conf.update(task_acks_late=True, broker_connection_timeout=3,
                   task_publish_retry_policy={"max_retries": 1})


@celery.task(bind=True, max_retries=8)
def transcribe(task: Task, job_id: str) -> None:
    with Session(get_engine()) as db:
        try:
            service.run(db, uuid.UUID(job_id))
        except (TemporaryProviderError, service.StillProcessing) as error:
            if task.request.retries >= 8:
                service.fail(db, uuid.UUID(job_id), "The provider took too long. Try again.")
                return
            raise task.retry(exc=error, countdown=5 * 2**task.request.retries) from error
