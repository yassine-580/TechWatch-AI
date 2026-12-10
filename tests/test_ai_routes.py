from unittest.mock import patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import ai_routes

app = FastAPI()
app.include_router(ai_routes.router)

client = TestClient(app, client=("127.0.0.1", 50000))
remote_client = TestClient(app, client=("192.0.2.10", 50000))


def test_status():

    response = client.get("/api/ai/status")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_analyze():

    with patch("backend.api.ai_routes.ArticleAnalyzer") as mock:

        mock.return_value.analyze.return_value = {
            "title": "Python",
            "summary": "Resume de test",
            "category": "Developpement logiciel",
            "keywords": ["Python", "Code", "Logiciel"],
            "score": 75
        }

        response = client.post(
            "/api/ai/analyze",
            json={
                "title": "Python",
                "content": "Article de test"
            }
        )

        assert response.status_code == 200
        assert response.json()["score"] == 75


def test_search():

    with patch("backend.api.ai_routes.VectorStore") as mock:

        mock.return_value.search.return_value = [
            {
                "id": "1",
                "title": "Python",
                "distance": 0.15
            }
        ]

        response = client.post(
            "/api/ai/search",
            json={"query": "Python", "limit": 3}
        )

        assert response.status_code == 200
        assert response.json()["count"] == 1


def test_chat():

    with patch("backend.api.ai_routes.RAGEngine") as mock:

        mock.return_value.ask.return_value = {
            "answer": "Reponse de test.",
            "sources": []
        }

        response = client.post(
            "/api/ai/chat",
            json={"question": "Qu'est-ce que Python ?"}
        )

        assert response.status_code == 200
        assert response.json()["answer"] == "Reponse de test."


def test_invalid_request():

    response = client.post(
        "/api/ai/chat",
        json={"question": ""}
    )

    assert response.status_code == 422


def test_service_unavailable():

    with patch("backend.api.ai_routes.RAGEngine") as mock:

        mock.return_value.ask.side_effect = RuntimeError(
            "Service indisponible"
        )

        response = client.post(
            "/api/ai/chat",
            json={"question": "Question de test"}
        )

        assert response.status_code == 503


def test_stats():

    with patch("backend.api.ai_routes.VectorStore") as mock:

        store = mock.return_value

        store.embedding_service.model = "test-model"

        store.collection.get.return_value = {
            "ids": ["1", "2"],
            "metadatas": [
                {
                    "title": "Python",
                    "category": "Developpement logiciel"
                },
                {
                    "title": "Cybersecurite",
                    "category": "Cybersecurite"
                }
            ]
        }

        response = client.get("/api/ai/stats")

        assert response.status_code == 200

        data = response.json()

        assert data["total_articles"] == 2
        assert data["total_categories"] == 2
        assert data["categories"]["Cybersecurite"] == 1
        assert len(data["articles"]) == 2


def test_empty_stats():

    with patch("backend.api.ai_routes.VectorStore") as mock:

        store = mock.return_value

        store.embedding_service.model = "test-model"

        store.collection.get.return_value = {
            "ids": [],
            "metadatas": []
        }

        response = client.get("/api/ai/stats")

        assert response.status_code == 200
        assert response.json()["total_articles"] == 0
        assert response.json()["total_categories"] == 0


@pytest.mark.parametrize(
    ("path", "payload"),
    [
        ("/api/ai/analyze", {"title": "Title", "content": "Content"}),
        ("/api/ai/search", {"query": "test", "limit": 1}),
        ("/api/ai/chat", {"question": "test", "limit": 1}),
        ("/api/ai/process", None),
    ],
)
def test_costly_routes_reject_non_loopback_clients(path, payload):
    response = remote_client.post(path, json=payload)

    assert response.status_code == 403


def test_remote_client_is_rejected_before_gemini_analysis():
    with patch("backend.api.ai_routes.ArticleAnalyzer") as analyzer:
        response = remote_client.post(
            "/api/ai/analyze",
            json={"title": "Title", "content": "Content"},
        )

    assert response.status_code == 403
    analyzer.assert_not_called()


def test_costly_routes_reject_forwarded_requests():
    response = client.post(
        "/api/ai/chat",
        json={"question": "test"},
        headers={"X-Forwarded-For": "127.0.0.1"},
    )

    assert response.status_code == 403


def test_process_limit_uses_configured_analysis_ceiling(monkeypatch):
    monkeypatch.setattr(ai_routes, "get_auto_analysis_limit", lambda: 3)
    with patch("backend.integration.pipeline.ArticlePipeline") as pipeline_class:
        pipeline_class.return_value.run.return_value = {"processed": 3}

        response = client.post("/api/ai/process")

    assert response.status_code == 200
    assert response.json() == {"processed": 3}
    pipeline_class.return_value.run.assert_called_once_with(limit=3)


def test_process_rejects_limit_above_configured_analysis_ceiling(monkeypatch):
    monkeypatch.setattr(ai_routes, "get_auto_analysis_limit", lambda: 3)
    with patch("backend.integration.pipeline.ArticlePipeline") as pipeline_class:
        response = client.post("/api/ai/process?limit=4")

    assert response.status_code == 400
    pipeline_class.assert_not_called()
