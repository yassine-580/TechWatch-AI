import logging

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from backend.ai.analyzer import ArticleAnalyzer

from backend.ai.exceptions import (
    GeminiBudgetExceeded,
    GeminiQuotaExceeded
)
from backend.rag.vector_store import VectorStore
from backend.rag.rag_engine import RAGEngine


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/ai",
    tags=["Intelligence artificielle"]
)


class ArticleRequest(BaseModel):

    title: str = Field(min_length=1, max_length=500)
    content: str = Field(min_length=1, max_length=30000)


class SearchRequest(BaseModel):

    query: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=5, ge=1, le=10)


class ChatRequest(BaseModel):

    question: str = Field(min_length=1, max_length=2000)
    limit: int = Field(default=3, ge=1, le=10)


@router.get("/status")
def status():

    return {
        "status": "ok",
        "service": "TechWatch AI"
    }


@router.post("/analyze")
def analyze_article(request: ArticleRequest):

    if not request.title.strip() or not request.content.strip():
        raise HTTPException(400, "Titre et contenu obligatoires.")

    try:

        analyzer = ArticleAnalyzer()

        return analyzer.analyze(
            request.title,
            request.content
        )

    except GeminiBudgetExceeded as exc:

        raise HTTPException(
            status_code=429,
            detail={
                "code": "GEMINI_BUDGET_EXCEEDED",
                "operation": exc.operation,
                "message": "Budget journalier Gemini epuise."
            }
        ) from exc

    except GeminiQuotaExceeded as exc:

        raise HTTPException(
            status_code=429,
            detail={
                "code": "GEMINI_QUOTA_EXCEEDED",
                "operation": exc.operation,
                "message": "Quota Google Gemini atteint. Reessayez plus tard."
            }
        ) from exc

    except Exception:
        logger.exception("Echec de l'analyse IA")
        raise HTTPException(503, "Service IA indisponible.")


@router.post("/search")
def search_articles(request: SearchRequest):

    if not request.query.strip():
        raise HTTPException(400, "Recherche obligatoire.")

    try:

        store = VectorStore()

        results = store.search(
            request.query,
            limit=request.limit
        )

        return {
            "query": request.query,
            "count": len(results),
            "results": results
        }

    except GeminiBudgetExceeded as exc:

        raise HTTPException(
            status_code=429,
            detail={
                "code": "GEMINI_BUDGET_EXCEEDED",
                "operation": exc.operation,
                "message": "Budget journalier Gemini epuise."
            }
        ) from exc

    except GeminiQuotaExceeded as exc:

        raise HTTPException(
            status_code=429,
            detail={
                "code": "GEMINI_QUOTA_EXCEEDED",
                "operation": exc.operation,
                "message": "Quota Google Gemini atteint. Reessayez plus tard."
            }
        ) from exc

    except Exception:
        logger.exception("Echec de la recherche")
        raise HTTPException(503, "Recherche indisponible.")


@router.post("/chat")
def chat(request: ChatRequest):

    if not request.question.strip():
        raise HTTPException(400, "Question obligatoire.")

    try:

        rag = RAGEngine()

        return rag.ask(
            request.question,
            limit=request.limit
        )

    except GeminiBudgetExceeded as exc:

        raise HTTPException(
            status_code=429,
            detail={
                "code": "GEMINI_BUDGET_EXCEEDED",
                "operation": exc.operation,
                "message": "Budget journalier Gemini epuise."
            }
        ) from exc

    except GeminiQuotaExceeded as exc:

        raise HTTPException(
            status_code=429,
            detail={
                "code": "GEMINI_QUOTA_EXCEEDED",
                "operation": exc.operation,
                "message": "Quota Google Gemini atteint. Reessayez plus tard."
            }
        ) from exc

    except Exception:
        logger.exception("Echec du RAG")
        raise HTTPException(503, "Assistant indisponible.")


@router.get("/stats")
def get_stats():

    from collections import Counter

    try:

        store = VectorStore()

        data = store.collection.get(
            include=["metadatas"]
        )

        articles = []
        categories = Counter()

        for article_id, metadata in zip(
            data["ids"],
            data["metadatas"] or []
        ):

            metadata = metadata or {}

            category = metadata.get(
                "category", "Autre"
            )

            categories[category] += 1

            articles.append({
                "id": article_id,
                "title": metadata.get("title", "Sans titre"),
                "category": category,
                "url": metadata.get("url", "")
            })

        return {
            "total_articles": len(articles),
            "total_categories": len(categories),
            "categories": dict(categories),
            "embedding_model": store.embedding_service.model,
            "articles": articles
        }

    except Exception:

        logger.exception("Echec des statistiques")

        raise HTTPException(
            503,
            "Statistiques indisponibles."
        )


@router.post("/process")
def process_articles(limit: int = 5):

    from backend.integration.pipeline import ArticlePipeline

    if not 1 <= limit <= 100:

        raise HTTPException(
            400,
            "La limite doit etre entre 1 et 100."
        )

    try:

        pipeline = ArticlePipeline()

        return pipeline.run(limit=limit)

    except Exception:

        logger.error("Echec du pipeline IA")

        raise HTTPException(
            503,
            "Pipeline indisponible."
        )


@router.get("/catalog")
def article_catalog():

    from backend.database.catalog import get_catalog

    try:

        return get_catalog()

    except Exception:

        logger.exception("Echec du catalogue RSS")

        raise HTTPException(
            503,
            "Catalogue indisponible."
        )


@router.get("/quota")
def get_quota_status():

    from backend.ai.quota_budget import get_daily_usage

    from backend.ai.quota_guard import (
        get_active_blocks,
        get_cooldown_minutes,
        utc_now
    )

    try:

        now = utc_now()

        usage = get_daily_usage(now=now)

        blocks = get_active_blocks(now=now)

        exhausted_operations = [
            operation
            for operation, details
            in usage["operations"].items()
            if details["remaining"] == 0
        ]

        return {
            "day": usage["day"],
            "timezone": "UTC",
            "operations": usage["operations"],
            "cooldown_minutes": get_cooldown_minutes(),
            "cooldown_active": bool(blocks),
            "blocked_operations": blocks,
            "budget_exceeded": bool(exhausted_operations),
            "budget_blocked_operations": exhausted_operations,
            "automatic_analysis_available": (
                not blocks and not exhausted_operations
            )
        }

    except Exception:

        logger.exception(
            "Echec de consultation des quotas Gemini"
        )

        raise HTTPException(
            503,
            "Statistiques des quotas indisponibles."
        )
