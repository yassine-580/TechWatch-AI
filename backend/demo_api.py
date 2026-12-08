import os

from fastapi import FastAPI
from backend.api.ai_routes import router

os.environ.setdefault(
    "CHROMA_DB_PATH",
    "data/chroma_demo"
)

app = FastAPI(
    title="TechWatch AI",
    description="API de veille technologique intelligente",
    version="1.0.0"
)

app.include_router(router)


@app.get("/")
def home():

    return {
        "message": "Bienvenue sur TechWatch AI"
    }
