from unittest.mock import Mock

import pytest
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy import inspect

from backend.database import database


def test_initialize_database_creates_articles_table(isolated_database):
    assert not isolated_database.DATABASE_PATH.exists()

    isolated_database.initialize_database()

    assert "articles" in inspect(isolated_database.engine).get_table_names()


def test_save_and_get_articles_deduplicates_by_link(isolated_database):
    isolated_database.initialize_database()
    articles = [
        {
            "title": "First",
            "link": "https://articles.invalid/one",
            "source": "Test source",
            "published": "2026-12-01",
            "content": "Body one",
        },
        {
            "title": "Duplicate in batch",
            "link": "https://articles.invalid/one",
            "source": "Other source",
            "published": None,
            "content": None,
        },
        {
            "title": "Second",
            "link": "https://articles.invalid/two",
            "source": "Test source",
            "published": None,
            "content": "Body two",
        },
    ]

    assert isolated_database.save_articles(articles) == 2
    assert isolated_database.save_articles(articles) == 0

    stored_articles = isolated_database.get_articles()
    assert [article.link for article in stored_articles] == [
        "https://articles.invalid/one",
        "https://articles.invalid/two",
    ]
    assert stored_articles[0].content == "Body one"


def test_database_enforces_unique_article_links(isolated_database):
    isolated_database.initialize_database()
    session = isolated_database.SessionLocal()

    try:
        session.add(database.Article(link="https://articles.invalid/duplicate"))
        session.commit()

        session.add(database.Article(link="https://articles.invalid/duplicate"))
        with pytest.raises(IntegrityError):
            session.commit()
        session.rollback()
    finally:
        session.close()


@pytest.mark.parametrize("operation", ["save", "get"])
def test_database_session_closes_after_sqlalchemy_error(monkeypatch, operation):
    session = Mock()
    monkeypatch.setattr(database, "SessionLocal", lambda: session)

    if operation == "save":
        session.query.return_value.filter_by.return_value.first.return_value = None
        session.commit.side_effect = SQLAlchemyError("simulated commit failure")
        database_operation = lambda: database.save_articles(
            [{"link": "https://articles.invalid/failure"}]
        )
    else:
        session.query.return_value.order_by.side_effect = SQLAlchemyError(
            "simulated query failure"
        )
        database_operation = database.get_articles

    with pytest.raises(SQLAlchemyError):
        database_operation()

    session.close.assert_called_once()
    if operation == "save":
        session.rollback.assert_called_once()
