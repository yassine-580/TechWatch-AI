import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import database as db
from backend.database.analysis_store import (
    save_analysis,
    mark_indexed
)
from backend.database.catalog import get_catalog
from backend.main import app


@pytest.fixture
def catalog_db(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'catalog.db'}"
    )

    monkeypatch.setattr(db, "engine", engine)

    monkeypatch.setattr(
        db,
        "SessionLocal",
        sessionmaker(bind=engine)
    )

    db.initialize_database()

    yield

    engine.dispose()


def populate_catalog():

    db.save_articles([
        {
            "title": "Article IA",
            "link": "https://example.com/ia",
            "source": "Source A",
            "content": "Contenu IA"
        },
        {
            "title": "Article Cloud",
            "link": "https://example.com/cloud",
            "source": "Source B",
            "content": "Contenu Cloud"
        }
    ])

    save_analysis(1, {
        "summary": "Resume IA",
        "category": "Intelligence artificielle",
        "keywords": ["IA"],
        "score": 80,
        "score_details": {"total": 80}
    })

    mark_indexed(1)


def test_empty_catalog(catalog_db):

    result = get_catalog()

    assert result["total_articles"] == 0
    assert result["articles"] == []


def test_catalog_contains_all_articles(catalog_db):

    populate_catalog()

    result = get_catalog()

    assert result["total_articles"] == 2
    assert result["analyzed_articles"] == 1
    assert result["indexed_articles"] == 1
    assert result["pending_articles"] == 1


def test_catalog_analysis_details(catalog_db):

    populate_catalog()

    articles = {
        article["id"]: article
        for article in get_catalog()["articles"]
    }

    assert articles[1]["summary"] == "Resume IA"
    assert articles[1]["score"] == 80
    assert articles[1]["indexed"] is True

    assert articles[2]["analyzed"] is False
    assert articles[2]["summary"] is None


def test_catalog_api(catalog_db):

    populate_catalog()

    client = TestClient(app)

    response = client.get("/api/ai/catalog")

    assert response.status_code == 200
    assert response.json()["total_articles"] == 2
