import pytest
from unittest.mock import Mock, patch
from google.genai import errors
from backend.ai.gemini import GeminiService


def test_retry_after_503():

    service = GeminiService.__new__(GeminiService)
    service.model = "test-model"
    service.client = Mock()

    error = errors.ServerError(
        503,
        {"error": {
            "code": 503,
            "message": "Service unavailable",
            "status": "UNAVAILABLE"
        }}
    )

    generate = service.client.models.generate_content

    generate.side_effect = [
        error,
        Mock(text="Reponse valide")
    ]

    with patch("backend.ai.gemini.time.sleep") as sleep:

        assert service.generate_text("Test") == "Reponse valide"

        sleep.assert_called_once_with(2)

    assert generate.call_count == 2


def test_retry_limit():

    service = GeminiService.__new__(GeminiService)
    service.model = "test-model"
    service.client = Mock()

    generate = service.client.models.generate_content

    generate.side_effect = errors.ServerError(
        503,
        {"error": {
            "code": 503,
            "message": "Unavailable",
            "status": "UNAVAILABLE"
        }}
    )

    with patch("backend.ai.gemini.time.sleep"):

        with pytest.raises(errors.ServerError):
            service.generate_text("Test")

    assert generate.call_count == 3



@pytest.fixture(autouse=True)
def isolate_daily_budget(monkeypatch):

    monkeypatch.setattr(
        "backend.ai.gemini.reserve_call",
        lambda operation: None
    )

    monkeypatch.setattr(
        "backend.ai.embeddings.reserve_call",
        lambda operation: None
    )
