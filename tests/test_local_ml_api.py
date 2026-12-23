import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import ml_routes


app = FastAPI()
app.include_router(ml_routes.router)

client = TestClient(app)


@pytest.mark.parametrize("version", ["v1", "v2", "v3"])
def test_local_classification(version):

    response = client.post(
        "/api/ai/classify-local",
        json={
            "title": "New Kubernetes deployment framework",
            "content": "Automated CI/CD pipelines deploy containers.",
            "model_version": version,
        },
    )

    assert response.status_code == 200

    result = response.json()

    assert result["model_version"] == version
    assert result["classification_source"] == "local_ml"
    assert result["category"] in result["probabilities"]
    assert len(result["probabilities"]) == 8

    assert 0 <= result["probability"] <= 1
    assert 0 <= result["margin"] <= 1

    assert sum(
        result["probabilities"].values()
    ) == pytest.approx(1.0)

    assert result["probability"] == pytest.approx(
        max(result["probabilities"].values())
    )


@pytest.mark.parametrize("payload", [
    {"title": ""},
    {"title": "   "},
    {"title": "Example", "model_version": "v99"},
])
def test_invalid_request(payload):

    response = client.post(
        "/api/ai/classify-local",
        json=payload,
    )

    assert response.status_code == 422


def test_model_unavailable(monkeypatch):

    def unavailable(version):
        raise FileNotFoundError("Model unavailable")

    monkeypatch.setattr(
        ml_routes,
        "get_classifier",
        unavailable,
    )

    response = client.post(
        "/api/ai/classify-local",
        json={"title": "Example"},
    )

    assert response.status_code == 503
