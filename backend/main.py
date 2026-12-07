"""Point d'entree de l'API FastAPI TechWatch AI."""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator, Dict

from fastapi import FastAPI

from backend.automation.scheduler import start_scheduler, stop_scheduler
from backend.api.routes import router
from backend.api.ai_routes import router as ai_router


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Demarre le planificateur avec l'API et l'arrete a sa fermeture."""
    try:
        start_scheduler()
        yield
    finally:
        await asyncio.to_thread(stop_scheduler)


app = FastAPI(title="TechWatch AI API", lifespan=lifespan)
app.include_router(router)
app.include_router(ai_router)


@app.get("/health", tags=["health"])
def health_check() -> Dict[str, str]:
    """Indique que l'API est disponible."""
    return {"status": "ok"}
