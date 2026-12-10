import logging
from threading import Lock

from backend.database.database import (
    initialize_database,
    get_articles
)

from backend.database.analysis_store import (
    get_analysis,
    save_analysis,
    mark_indexed
)

from backend.ai.analyzer import ArticleAnalyzer
from backend.ai.exceptions import (
    GeminiQuotaExceeded,
    GeminiBudgetExceeded
)
from backend.rag.vector_store import VectorStore


logger = logging.getLogger(__name__)
pipeline_lock = Lock()


class ArticlePipeline:

    def __init__(self, analyzer=None, vector_store=None):

        self.analyzer = analyzer
        self.vector_store = vector_store

    def run(self, limit=5):

        if not 1 <= limit <= 100:
            raise ValueError("Limite invalide.")

        with pipeline_lock:
            return self._run(limit)

    def _run(self, limit):

        initialize_database()
        articles = get_articles()

        result = {
            "total_articles": len(articles),
            "processed": 0,
            "analyzed": 0,
            "indexed": 0,
            "skipped": 0,
            "failed": 0,
            "quota_exceeded": False,
            "quota_operation": None,
            "budget_exceeded": False,
            "budget_operation": None
        }

        for article in articles:

            if result["processed"] >= limit:
                break

            title = (article.title or "").strip()
            content = (article.content or "").strip()

            if not title or not content:

                result["skipped"] += 1
                continue

            article_id = f"rss-{article.id}"

            try:

                analysis = get_analysis(article.id)

                if analysis and analysis["indexed"]:

                    if self.vector_store is None:
                        self.vector_store = VectorStore()

                    existing = self.vector_store.collection.get(
                        ids=[article_id],
                        include=[]
                    )

                    if existing["ids"]:

                        result["skipped"] += 1
                        continue

            except GeminiBudgetExceeded as exc:

                result["processed"] += 1
                result["failed"] += 1
                result["budget_exceeded"] = True
                result["budget_operation"] = exc.operation

                logger.warning(
                    "Cycle IA interrompu : budget journalier atteint."
                )

                break

            except GeminiQuotaExceeded as exc:

                result["processed"] += 1
                result["failed"] += 1
                result["quota_exceeded"] = True
                result["quota_operation"] = exc.operation

                logger.warning(
                    "Cycle IA interrompu : limite Gemini atteinte."
                )

                break

            except Exception:

                result["processed"] += 1
                result["failed"] += 1

                logger.error(
                    "Echec de verification de l'article %s",
                    article.id
                )

                continue

            result["processed"] += 1

            try:

                if analysis is None:

                    if self.analyzer is None:
                        self.analyzer = ArticleAnalyzer()

                    analysis = self.analyzer.analyze(
                        title,
                        content
                    )

                    save_analysis(article.id, analysis)

                    result["analyzed"] += 1

                if self.vector_store is None:
                    self.vector_store = VectorStore()

                self.vector_store.add_article(
                    article_id=article_id,
                    title=title,
                    content=content,
                    category=analysis["category"],
                    url=article.link
                )

                mark_indexed(article.id)

                result["indexed"] += 1

            except GeminiBudgetExceeded as exc:

                result["failed"] += 1
                result["budget_exceeded"] = True
                result["budget_operation"] = exc.operation

                logger.warning(
                    "Cycle IA interrompu : budget journalier atteint."
                )

                break

            except GeminiQuotaExceeded as exc:

                result["failed"] += 1
                result["quota_exceeded"] = True
                result["quota_operation"] = exc.operation

                logger.warning(
                    "Cycle IA interrompu sur article %s : limite Gemini atteinte.",
                    article.id
                )

                break

            except Exception:

                logger.error(
                    "Echec du traitement de l'article %s",
                    article.id
                )

                result["failed"] += 1

        return result
