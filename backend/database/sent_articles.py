"""Historique des articles inclus dans un bulletin transmis avec succes."""

from datetime import datetime, timezone
from typing import Iterable

from sqlalchemy import Column, ForeignKey, Integer, String
from sqlalchemy.dialects.sqlite import insert

from backend.database import database as db


class SentArticle(db.Base):
    """Article deja inclus dans un bulletin envoye."""

    __tablename__ = "sent_articles"

    article_id = Column(
        Integer,
        ForeignKey("articles.id"),
        primary_key=True,
    )

    sent_at = Column(
        String,
        nullable=False,
    )


def get_sent_article_ids() -> set[int]:
    """Retourne les identifiants des articles deja envoyes."""

    db.initialize_database()

    with db.SessionLocal() as session:
        return {
            row[0]
            for row in session.query(
                SentArticle.article_id
            ).all()
        }


def mark_articles_as_sent(
    article_ids: Iterable[int],
) -> int:
    """Enregistre les articles transmis apres succes SMTP."""

    ids = list(article_ids)

    if any(
        type(article_id) is not int or article_id <= 0
        for article_id in ids
    ):
        raise ValueError(
            "Les identifiants doivent etre des entiers positifs."
        )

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
                raise ValueError(
                    "Un ou plusieurs articles sont inexistants."
                )

            # Tous les articles du meme bulletin partagent
            # le meme horodatage UTC.
            sent_at = datetime.now(
                timezone.utc
            ).isoformat()

            statement = insert(SentArticle).values([
                {
                    "article_id": article_id,
                    "sent_at": sent_at,
                }
                for article_id in ids
            ])

            statement = statement.on_conflict_do_nothing(
                index_elements=["article_id"]
            )

            result = session.execute(statement)

            inserted_count = result.rowcount

            session.commit()

            return inserted_count

        except Exception:
            session.rollback()
            raise
