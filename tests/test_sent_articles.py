"""Tests de persistance de l'historique des articles envoyes."""

from datetime import datetime
from unittest.mock import patch

import pytest

from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from backend.database import database as db
from backend.database import sent_articles


@pytest.fixture
def temporary_database(tmp_path, monkeypatch):
    """Utilise une base SQLite temporaire et independante."""

    database_path = tmp_path / "sent_test.db"

    engine = create_engine(
        f"sqlite:///{database_path}"
    )

    monkeypatch.setattr(
        db,
        "engine",
        engine,
    )

    monkeypatch.setattr(
        db,
        "SessionLocal",
        sessionmaker(bind=engine),
    )

    db.initialize_database()

    with db.SessionLocal() as session:

        session.add_all([
            db.Article(
                id=1,
                title="Article IA",
                link="https://example.invalid/1",
            ),
            db.Article(
                id=2,
                title="Article Cloud",
                link="https://example.invalid/2",
            ),
            db.Article(
                id=3,
                title="Article Cybersecurity",
                link="https://example.invalid/3",
            ),
        ])

        session.commit()

    try:
        yield database_path

    finally:
        engine.dispose()


def test_empty_history(temporary_database):

    assert (
        sent_articles.get_sent_article_ids()
        == set()
    )


def test_mark_articles_as_sent(temporary_database):

    count = sent_articles.mark_articles_as_sent(
        [1, 2]
    )

    assert count == 2

    assert (
        sent_articles.get_sent_article_ids()
        == {1, 2}
    )


def test_duplicate_articles(temporary_database):

    assert sent_articles.mark_articles_as_sent(
        [1]
    ) == 1

    assert sent_articles.mark_articles_as_sent(
        [1, 1]
    ) == 0

    assert (
        sent_articles.get_sent_article_ids()
        == {1}
    )


def test_duplicate_ids_in_same_batch(
    temporary_database
):

    assert sent_articles.mark_articles_as_sent(
        [1, 1, 2]
    ) == 2

    assert (
        sent_articles.get_sent_article_ids()
        == {1, 2}
    )


def test_empty_batch(temporary_database):

    assert sent_articles.mark_articles_as_sent(
        []
    ) == 0

    assert (
        sent_articles.get_sent_article_ids()
        == set()
    )


@pytest.mark.parametrize(
    "ids",
    [
        [0],
        [-1],
        ["1"],
        [True],
        [1.5],
        [None],
        [1, False],
    ],
)
def test_invalid_ids(
    temporary_database, ids
):

    with pytest.raises(ValueError):

        sent_articles.mark_articles_as_sent(
            ids
        )

    assert (
        sent_articles.get_sent_article_ids()
        == set()
    )


def test_unknown_article(temporary_database):

    with pytest.raises(ValueError):

        sent_articles.mark_articles_as_sent(
            [1, 999]
        )

    assert (
        sent_articles.get_sent_article_ids()
        == set()
    )


def test_sent_timestamp(temporary_database):

    sent_articles.mark_articles_as_sent(
        [1]
    )

    with db.SessionLocal() as session:

        row = session.get(
            sent_articles.SentArticle,
            1,
        )

        timestamp = datetime.fromisoformat(
            row.sent_at
        )

        assert timestamp.tzinfo is not None

        assert (
            timestamp.utcoffset().total_seconds()
            == 0
        )


def test_sent_table_initialized(
    temporary_database
):

    inspector = inspect(db.engine)

    assert inspector.has_table(
        "sent_articles"
    )

    primary_key = inspector.get_pk_constraint(
        "sent_articles"
    )

    assert primary_key["constrained_columns"] == [
        "article_id"
    ]

    foreign_keys = inspector.get_foreign_keys(
        "sent_articles"
    )

    assert any(
        key["constrained_columns"] == ["article_id"]
        and key["referred_table"] == "articles"
        and key["referred_columns"] == ["id"]
        for key in foreign_keys
    )


def test_history_survives_initialization(
    temporary_database
):

    sent_articles.mark_articles_as_sent(
        [1]
    )

    db.initialize_database()

    assert (
        sent_articles.get_sent_article_ids()
        == {1}
    )


def test_sent_history_is_persisted_and_idempotent(
    temporary_database
):

    assert (
        sent_articles.get_sent_article_ids()
        == set()
    )

    assert sent_articles.mark_articles_as_sent(
        [1, 2, 2]
    ) == 2

    assert (
        sent_articles.get_sent_article_ids()
        == {1, 2}
    )

    assert sent_articles.mark_articles_as_sent(
        [1, 2]
    ) == 0

    assert (
        sent_articles.get_sent_article_ids()
        == {1, 2}
    )


def test_sent_history_rejects_unknown_or_invalid_ids(
    temporary_database
):

    with pytest.raises(ValueError):

        sent_articles.mark_articles_as_sent(
            [1, 999]
        )

    with pytest.raises(ValueError):

        sent_articles.mark_articles_as_sent(
            [True]
        )

    assert (
        sent_articles.get_sent_article_ids()
        == set()
    )


def test_shared_batch_timestamp(
    temporary_database
):

    sent_articles.mark_articles_as_sent(
        [1, 2]
    )

    with db.SessionLocal() as session:

        first = session.get(
            sent_articles.SentArticle,
            1,
        )

        second = session.get(
            sent_articles.SentArticle,
            2,
        )

        assert first.sent_at == second.sent_at


def test_existing_timestamp_preserved(
    temporary_database
):

    sent_articles.mark_articles_as_sent(
        [1]
    )

    with db.SessionLocal() as session:

        row = session.get(
            sent_articles.SentArticle,
            1,
        )

        original_timestamp = row.sent_at

    assert sent_articles.mark_articles_as_sent(
        [1, 2]
    ) == 1

    with db.SessionLocal() as session:

        row = session.get(
            sent_articles.SentArticle,
            1,
        )

        assert row.sent_at == original_timestamp

    assert (
        sent_articles.get_sent_article_ids()
        == {1, 2}
    )


def test_history_survives_database_reopening(
    temporary_database, monkeypatch
):

    sent_articles.mark_articles_as_sent(
        [1, 2]
    )

    reopened_engine = create_engine(
        f"sqlite:///{temporary_database}"
    )

    try:

        with monkeypatch.context() as context:

            context.setattr(
                db,
                "engine",
                reopened_engine,
            )

            context.setattr(
                db,
                "SessionLocal",
                sessionmaker(bind=reopened_engine),
            )

            assert (
                sent_articles.get_sent_article_ids()
                == {1, 2}
            )

    finally:
        reopened_engine.dispose()


def test_transaction_rollback_on_commit_failure(
    temporary_database
):

    sent_articles.mark_articles_as_sent(
        [1]
    )

    with db.SessionLocal() as session:

        with patch.object(
            db,
            "SessionLocal",
            return_value=session,
        ), patch.object(
            session,
            "commit",
            side_effect=RuntimeError(
                "Synthetic commit failure"
            ),
        ):

            with pytest.raises(
                RuntimeError,
                match="Synthetic commit failure",
            ):

                sent_articles.mark_articles_as_sent(
                    [2, 3]
                )

    assert (
        sent_articles.get_sent_article_ids()
        == {1}
    )


def test_generator_identifiers(
    temporary_database
):

    identifiers = (
        article_id
        for article_id in [1, 2, 2, 3]
    )

    assert sent_articles.mark_articles_as_sent(
        identifiers
    ) == 3

    assert (
        sent_articles.get_sent_article_ids()
        == {1, 2, 3}
    )
