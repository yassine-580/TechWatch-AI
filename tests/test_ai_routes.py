from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from backend.api.ai_routes import router

app = FastAPI()
app.include_router(router)

client = TestClient(app)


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
