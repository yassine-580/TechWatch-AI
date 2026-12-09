"""Routes HTTP pour l'ingestion RSS et la consultation des articles."""

from typing import List, Optional
from urllib.parse import urldefrag

from fastapi import APIRouter, HTTPException
from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field, TypeAdapter
from sqlalchemy.exc import SQLAlchemyError

from backend.automation.scheduler import get_scheduler_config
from backend.collection.ingestion_service import collect_and_store_articles
from backend.database.database import Article, get_articles, initialize_database


router = APIRouter(prefix="/api", tags=["articles"])
_HTTP_URL_ADAPTER = TypeAdapter(AnyHttpUrl)


def _normalize_feed_url(feed_url: AnyHttpUrl | str) -> Optional[str]:
    try:
        normalized_url = str(_HTTP_URL_ADAPTER.validate_python(feed_url))
    except ValueError:
        return None

    return urldefrag(normalized_url).url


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
        configured_feed_urls = {
            normalized_url
            for feed_url in get_scheduler_config().feed_urls
            if (normalized_url := _normalize_feed_url(feed_url)) is not None
        }
    except ValueError as exc:
        raise HTTPException(
            status_code=503,
            detail="Configuration des flux RSS indisponible.",
        ) from exc

    requested_feed_urls = []
    for feed_url in request.feed_urls:
        normalized_url = _normalize_feed_url(feed_url)
        if normalized_url is None or normalized_url not in configured_feed_urls:
            raise HTTPException(
                status_code=403,
                detail="Un flux RSS demandé n'est pas configuré.",
            )
        requested_feed_urls.append(normalized_url)

    try:
        result = collect_and_store_articles(requested_feed_urls)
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
