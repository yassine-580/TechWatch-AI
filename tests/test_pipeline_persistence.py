from unittest.mock import Mock

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import database as db

from backend.database.analysis_store import (
    get_analysis,
    save_analysis,
    mark_indexed
)

from backend.integration.pipeline import ArticlePipeline
from backend.rag.vector_store import VectorStore


@pytest.fixture
def isolated_database(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}"
    )

    monkeypatch.setattr(db, "engine", engine)

    monkeypatch.setattr(
        db,
        "SessionLocal",
        sessionmaker(bind=engine)
    )

    db.initialize_database()

    db.save_articles([{
        "title": "Python et intelligence artificielle",
        "content": "Article de test technologique.",
        "link": "https://example.com/test",
        "source": "Test RSS",
        "published": "2026-12-08"
    }])

    yield

    engine.dispose()


def sample_analysis():

    return {
        "summary": "Resume de test",
        "category": "Intelligence artificielle",
        "keywords": ["Python", "IA", "Code"],
        "score": 80,
        "score_details": {
            "technology": 35,
            "importance": 25,
            "innovation": 15,
            "professional": 5,
            "total": 80
        }
    }


def test_analysis_persistence(isolated_database):

    save_analysis(1, sample_analysis())

    result = get_analysis(1)

    assert result["score"] == 80
    assert result["indexed"] is False
    assert result["keywords"] == ["Python", "IA", "Code"]

    mark_indexed(1)

    assert get_analysis(1)["indexed"] is True


def test_real_pipeline_persistence(
    isolated_database, tmp_path
):

    analyzer = Mock()
    analyzer.analyze.return_value = sample_analysis()

    embeddings = Mock()
    embeddings.model = "test-embedding"
    embeddings.embed.return_value = [0.1, 0.2, 0.3]

    store = VectorStore(
        path=str(tmp_path / "chroma"),
        embedding_service=embeddings
    )

    pipeline = ArticlePipeline(analyzer, store)

    first = pipeline.run()

    assert first["analyzed"] == 1
    assert first["indexed"] == 1
    assert first["failed"] == 0
    assert store.count() == 1
    assert get_analysis(1)["indexed"] is True

    second = pipeline.run()

    assert second["skipped"] == 1
    assert second["analyzed"] == 0

    analyzer.analyze.assert_called_once()


def test_restore_missing_vector(
    isolated_database, tmp_path
):

    save_analysis(1, sample_analysis())
    mark_indexed(1)

    analyzer = Mock()

    embeddings = Mock()
    embeddings.model = "test-embedding"
    embeddings.embed.return_value = [0.1, 0.2, 0.3]

    store = VectorStore(
        path=str(tmp_path / "chroma"),
        embedding_service=embeddings
    )

    assert store.count() == 0

    pipeline = ArticlePipeline(analyzer, store)

    result = pipeline.run()

    assert result["analyzed"] == 0
    assert result["indexed"] == 1
    assert result["failed"] == 0
    assert store.count() == 1

    analyzer.analyze.assert_not_called()

    assert get_analysis(1)["indexed"] is True
