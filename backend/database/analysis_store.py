from sqlalchemy import Column, Integer, String, Text
from sqlalchemy import Boolean, ForeignKey, JSON

from backend.database import database as db


class ArticleAnalysis(db.Base):

    __tablename__ = "article_analyses"

    article_id = Column(
        Integer,
        ForeignKey("articles.id"),
        primary_key=True
    )

    summary = Column(Text, nullable=False)
    category = Column(String, nullable=False)
    keywords = Column(JSON, nullable=False)
    score = Column(Integer, nullable=False)
    score_details = Column(JSON, nullable=False)
    indexed = Column(Boolean, default=False, nullable=False)


def get_analysis(article_id):

    with db.SessionLocal() as session:

        row = session.get(ArticleAnalysis, article_id)

        if row is None:
            return None

        return {
            "summary": row.summary,
            "category": row.category,
            "keywords": row.keywords,
            "score": row.score,
            "score_details": row.score_details,
            "indexed": row.indexed
        }


def save_analysis(article_id, result):

    with db.SessionLocal() as session:

        row = session.get(ArticleAnalysis, article_id)

        if row is None:

            row = ArticleAnalysis(article_id=article_id)

            session.add(row)

        row.summary = result["summary"]
        row.category = result["category"]
        row.keywords = result["keywords"]
        row.score = result["score"]
        row.score_details = result["score_details"]
        row.indexed = False

        session.commit()


def mark_indexed(article_id):

    with db.SessionLocal() as session:

        row = session.get(ArticleAnalysis, article_id)

        if row is None:
            raise ValueError("Analyse introuvable.")

        row.indexed = True

        session.commit()
