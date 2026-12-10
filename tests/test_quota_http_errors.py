from unittest.mock import patch

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api.ai_routes import router

from backend.ai.exceptions import (
    GeminiBudgetExceeded,
    GeminiQuotaExceeded
)


app = FastAPI()

app.include_router(router)

client = TestClient(app, client=("127.0.0.1", 50000))


@pytest.mark.parametrize(
    "endpoint, payload, service, method, operation",
    [
        (
            "analyze",
            {
                "title": "Python",
                "content": "Article de test"
            },
            "ArticleAnalyzer",
            "analyze",
            "generate_text"
        ),
        (
            "search",
            {"query": "Python"},
            "VectorStore",
            "search",
            "embed"
        ),
        (
            "chat",
            {"question": "Qu'est-ce que Python ?"},
            "RAGEngine",
            "ask",
            "generate_text"
        )
    ]
)
@pytest.mark.parametrize(
    "exception_class, expected_code",
    [
        (
            GeminiBudgetExceeded,
            "GEMINI_BUDGET_EXCEEDED"
        ),
        (
            GeminiQuotaExceeded,
            "GEMINI_QUOTA_EXCEEDED"
        )
    ]
)
def test_gemini_limit_http_response(
    endpoint,
    payload,
    service,
    method,
    operation,
    exception_class,
    expected_code
):

    with patch(
        f"backend.api.ai_routes.{service}"
    ) as mock:

        target = getattr(
            mock.return_value,
            method
        )

        target.side_effect = exception_class(
            operation
        )

        response = client.post(
            f"/api/ai/{endpoint}",
            json=payload
        )

    assert response.status_code == 429

    detail = response.json()["detail"]

    assert detail["code"] == expected_code

    assert detail["operation"] == operation

    assert detail["message"]


def test_other_error_remains_503():

    with patch(
        "backend.api.ai_routes.ArticleAnalyzer"
    ) as mock:

        mock.return_value.analyze.side_effect = (
            RuntimeError("Service unavailable")
        )

        response = client.post(
            "/api/ai/analyze",
            json={
                "title": "Python",
                "content": "Article de test"
            }
        )

    assert response.status_code == 503

    assert response.json()["detail"] == (
        "Service IA indisponible."
    )
