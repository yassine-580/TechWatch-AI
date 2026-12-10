"""Historique des articles inclus dans un bulletin transmis avec succès."""

from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.dialects.sqlite import insert

from backend.database import database as db


class SentArticle(db.Base):
    __tablename__ = "sent_articles"

    article_id = Column(
        Integer,
        ForeignKey("articles.id"),
        primary_key=True,
    )
    sent_at = Column(String, nullable=False)


def get_sent_article_ids() -> set[int]:
    db.initialize_database()
    with db.SessionLocal() as session:
        return {row[0] for row in session.query(SentArticle.article_id).all()}


def mark_articles_as_sent(article_ids: Iterable[int]) -> int:
    ids = list(article_ids)
    if any(type(article_id) is not int or article_id <= 0 for article_id in ids):
        raise ValueError("Les identifiants doivent être des entiers positifs.")

    ids = sorted(set(ids))
    if not ids:
        return 0

    db.initialize_database()
    with db.SessionLocal() as session:
        try:
            existing_ids = {
                row[0]
                for row in session.query(db.Article.id)
                .filter(db.Article.id.in_(ids))
                .all()
            }
            if existing_ids != set(ids):
                raise ValueError("Un ou plusieurs articles sont inexistants.")

            statement = insert(SentArticle).values(
                [
                    {
                        "article_id": article_id,
                        "sent_at": datetime.now(timezone.utc).isoformat(),
                    }
                    for article_id in ids
                ]
            )
            result = session.execute(
                statement.on_conflict_do_nothing(index_elements=["article_id"])
            )
            session.commit()
            return result.rowcount
        except Exception:
            session.rollback()
            raise
