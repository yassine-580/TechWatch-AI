from types import SimpleNamespace

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import routes


def _client():
    app = FastAPI()
    app.include_router(routes.router)
    return TestClient(app)


def test_post_ingest_uses_service_and_returns_counts(monkeypatch):
    received_urls = []
    monkeypatch.setattr(
        routes,
        "get_scheduler_config",
        lambda: SimpleNamespace(feed_urls=("https://feeds.invalid/rss",)),
    )

    def fake_ingest(feed_urls):
        received_urls.extend(feed_urls)
        return {"collected_count": 5, "stored_count": 3}

    monkeypatch.setattr(routes, "collect_and_store_articles", fake_ingest)

    with _client() as client:
        response = client.post(
            "/api/ingest",
            json={"feed_urls": ["https://feeds.invalid/rss"]},
        )

    assert response.status_code == 200
    assert response.json() == {"collected_count": 5, "stored_count": 3}
    assert received_urls == ["https://feeds.invalid/rss"]


def test_post_ingest_rejects_unconfigured_feed_without_collecting(monkeypatch):
    ingest = lambda _feed_urls: pytest.fail("unconfigured feed was collected")
    monkeypatch.setattr(routes, "collect_and_store_articles", ingest)
    monkeypatch.setattr(
        routes,
        "get_scheduler_config",
        lambda: SimpleNamespace(feed_urls=("https://feeds.invalid/rss",)),
    )

    with _client() as client:
        response = client.post(
            "/api/ingest",
            json={"feed_urls": ["http://127.0.0.1:8000/admin"]},
        )

    assert response.status_code == 403
    assert response.json()["detail"] == "Un flux RSS demandé n'est pas configuré."


def test_post_ingest_rejects_invalid_or_empty_url_lists(monkeypatch):
    ingest = lambda _feed_urls: {"collected_count": 0, "stored_count": 0}
    monkeypatch.setattr(routes, "collect_and_store_articles", ingest)

    with _client() as client:
        invalid_url = client.post(
            "/api/ingest",
            json={"feed_urls": ["file:///not-an-http-feed"]},
        )
        empty_list = client.post("/api/ingest", json={"feed_urls": []})

    assert invalid_url.status_code == 422
    assert empty_list.status_code == 422


def test_get_articles_returns_rows_from_isolated_database(isolated_database):
    isolated_database.initialize_database()
    isolated_database.save_articles(
        [
            {
                "title": "Stored article",
                "link": "https://articles.invalid/stored",
                "source": "Test source",
                "published": "2026-12-01",
                "content": "Stored body",
            }
        ]
    )

    with _client() as client:
        response = client.get("/api/articles")

    assert response.status_code == 200
    assert response.json()[0]["title"] == "Stored article"
    assert response.json()[0]["link"] == "https://articles.invalid/stored"
