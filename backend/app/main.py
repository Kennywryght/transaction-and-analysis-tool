from fastapi import FastAPI

from app.core.logging import setup_logging
from app.modules.health.router import router as health_router

app = FastAPI(title="Transcription and Analysis Tool", version="0.1.0")
setup_logging(app)
app.include_router(health_router, prefix="/api/v1")
