from backend.database import database as db
from backend.database.analysis_store import ArticleAnalysis


def get_catalog():

    db.initialize_database()

    with db.SessionLocal() as session:

        rows = (
            session.query(db.Article, ArticleAnalysis)
            .outerjoin(
                ArticleAnalysis,
                db.Article.id == ArticleAnalysis.article_id
            )
            .order_by(db.Article.id.desc())
            .all()
        )

        articles = []

        for article, analysis in rows:

            articles.append({
                "id": article.id,
                "title": article.title or "Sans titre",
                "url": article.link,
                "source": article.source or "Inconnue",
                "published": article.published or "",
                "content": article.content or "",
                "analyzed": analysis is not None,
                "indexed": bool(
                    analysis and analysis.indexed
                ),
                "summary": analysis.summary if analysis else None,
                "category": analysis.category if analysis else None,
                "keywords": analysis.keywords if analysis else [],
                "score": analysis.score if analysis else None
            })

        analyzed = sum(
            item["analyzed"] for item in articles
        )

        indexed = sum(
            item["indexed"] for item in articles
        )

        return {
            "total_articles": len(articles),
            "analyzed_articles": analyzed,
            "indexed_articles": indexed,
            "pending_articles": len(articles) - analyzed,
            "articles": articles
        }
