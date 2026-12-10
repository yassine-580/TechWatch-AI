import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import database as db
from backend.database import sent_articles


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'sent_test.db'}"
    )

    monkeypatch.setattr(db, "engine", engine)

    monkeypatch.setattr(
        db,
        "SessionLocal",
        sessionmaker(bind=engine)
    )

    db.initialize_database()

    with db.SessionLocal() as session:

        session.add_all([
            db.Article(
                id=1,
                title="Article IA",
                link="https://example.com/1"
            ),
            db.Article(
                id=2,
                title="Article Cloud",
                link="https://example.com/2"
            )
        ])

        session.commit()

    yield

    engine.dispose()


def test_empty_history(temporary_database):

    assert sent_articles.get_sent_article_ids() == set()


def test_mark_articles_as_sent(temporary_database):

    count = sent_articles.mark_articles_as_sent([1, 2])

    assert count == 2

    assert sent_articles.get_sent_article_ids() == {1, 2}


def test_duplicate_articles(temporary_database):

    assert sent_articles.mark_articles_as_sent([1]) == 1

    assert sent_articles.mark_articles_as_sent([1, 1]) == 0

    assert sent_articles.get_sent_article_ids() == {1}


def test_duplicate_ids_in_same_batch(temporary_database):

    count = sent_articles.mark_articles_as_sent([1, 1, 2])

    assert count == 2


def test_empty_batch(temporary_database):

    assert sent_articles.mark_articles_as_sent([]) == 0


def test_invalid_ids(temporary_database):

    for ids in [[0], [-1], ["1"], [True]]:

        with pytest.raises(ValueError):

            sent_articles.mark_articles_as_sent(ids)


def test_unknown_article(temporary_database):

    with pytest.raises(ValueError):

        sent_articles.mark_articles_as_sent([1, 999])

    assert sent_articles.get_sent_article_ids() == set()


def test_sent_timestamp(temporary_database):

    sent_articles.mark_articles_as_sent([1])

    with db.SessionLocal() as session:

        row = session.get(
            sent_articles.SentArticle, 1
        )

        assert row.sent_at.endswith("+00:00")


def test_sent_table_initialized(temporary_database):

    from sqlalchemy import inspect

    db.initialize_database()

    inspector = inspect(db.engine)

    assert inspector.has_table("sent_articles")

    primary_key = inspector.get_pk_constraint(
        "sent_articles"
    )

    assert primary_key["constrained_columns"] == [
        "article_id"
    ]


def test_history_survives_initialization(
    temporary_database
):

    sent_articles.mark_articles_as_sent([1])

    db.initialize_database()

    assert sent_articles.get_sent_article_ids() == {1}
