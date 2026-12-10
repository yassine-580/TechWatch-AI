from datetime import datetime, timezone

from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.dialects.sqlite import insert

from backend.database import database as db


class SentArticle(db.Base):

    __tablename__ = "sent_articles"

    article_id = Column(
        Integer,
        ForeignKey("articles.id"),
        primary_key=True
    )

    sent_at = Column(
        String,
        nullable=False
    )


def get_sent_article_ids():

    db.initialize_database()

    with db.SessionLocal() as session:

        rows = session.query(
            SentArticle.article_id
        ).all()

        return {row[0] for row in rows}


def mark_articles_as_sent(article_ids):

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

            sent_at = datetime.now(
                timezone.utc
            ).isoformat()

            statement = insert(SentArticle).values([
                {
                    "article_id": article_id,
                    "sent_at": sent_at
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
