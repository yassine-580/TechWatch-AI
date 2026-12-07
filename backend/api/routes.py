"""Routes HTTP pour l'ingestion RSS et la consultation des articles."""

from typing import List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field
from sqlalchemy.exc import SQLAlchemyError

from backend.collection.ingestion_service import collect_and_store_articles
from backend.database.database import Article, get_articles, initialize_database


router = APIRouter(prefix="/api", tags=["articles"])


class IngestRequest(BaseModel):
    """Liste de flux RSS à collecter."""

    feed_urls: List[AnyHttpUrl] = Field(min_length=1)


class IngestResponse(BaseModel):
    """Compteurs retournés après une ingestion."""

    collected_count: int
    stored_count: int


class ArticleResponse(BaseModel):
    """Article renvoyé par l'API."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: Optional[str]
    link: str
    source: Optional[str]
    published: Optional[str]
    content: Optional[str]


@router.post("/ingest", response_model=IngestResponse)
def ingest_articles(request: IngestRequest) -> IngestResponse:
    """Collecte les flux demandés et enregistre les nouveaux articles."""
    try:
        result = collect_and_store_articles(
            [str(feed_url) for feed_url in request.feed_urls]
        )
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de l'enregistrement des articles.",
        ) from exc

    return IngestResponse(**result)


@router.get("/articles", response_model=List[ArticleResponse])
def list_articles() -> List[Article]:
    """Retourne les articles actuellement stockés."""
    try:
        initialize_database()
        return get_articles()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=500,
            detail="Erreur lors de la lecture des articles.",
        ) from exc
