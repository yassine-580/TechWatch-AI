"""Point d'entree de l'API FastAPI TechWatch AI."""

import asyncio
import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict

from fastapi import FastAPI

from backend.automation.scheduler import start_scheduler, stop_scheduler
from backend.api.routes import router
from backend.api.ai_routes import router as ai_router


def configure_scheduler_logging() -> None:
    """Expose scheduler lifecycle logs through Uvicorn."""
    scheduler_logger = logging.getLogger(
        "backend.automation.scheduler"
    )

    uvicorn_logger = logging.getLogger("uvicorn.error")

    if uvicorn_logger.hasHandlers():
        scheduler_logger.parent = uvicorn_logger

    scheduler_logger.setLevel(logging.INFO)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Demarre le planificateur avec l'API et l'arrete a sa fermeture."""
    configure_scheduler_logging()
    try:
        start_scheduler()
        yield
    finally:
        await asyncio.to_thread(stop_scheduler)


app = FastAPI(title="TechWatch AI API", lifespan=lifespan)
app.include_router(router)
app.include_router(ai_router)
from backend.api.ml_routes import router as ml_router
app.include_router(ml_router)


@app.get("/health", tags=["health"])
def health_check() -> Dict[str, str]:
    """Indique que l'API est disponible."""
    return {"status": "ok"}
