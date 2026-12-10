from unittest.mock import Mock, patch

import pytest

from google.genai import errors

from backend.ai.gemini import GeminiService
from backend.ai.embeddings import EmbeddingService
from backend.ai.exceptions import GeminiQuotaExceeded


def make_api_error(code, status):

    return errors.ClientError(
        code,
        {
            "error": {
                "code": code,
                "message": "Test API error",
                "status": status
            }
        }
    )


def make_gemini_service():

    service = GeminiService.__new__(GeminiService)

    service.model = "test-model"
    service.client = Mock()

    return service


def make_embedding_service():

    service = EmbeddingService.__new__(
        EmbeddingService
    )

    service.model = "test-embedding-model"
    service.client = Mock()

    return service


def test_generation_quota_exceeded():

    service = make_gemini_service()

    generate = service.client.models.generate_content

    generate.side_effect = make_api_error(
        429, "RESOURCE_EXHAUSTED"
    )

    with patch("backend.ai.gemini.time.sleep") as sleep:

        with pytest.raises(GeminiQuotaExceeded) as exc:

            service.generate_text("Test")

        assert exc.value.operation == "generate_text"

        sleep.assert_not_called()

    assert generate.call_count == 1


def test_embedding_quota_exceeded():

    service = make_embedding_service()

    embed = service.client.models.embed_content

    embed.side_effect = make_api_error(
        429, "RESOURCE_EXHAUSTED"
    )

    with pytest.raises(GeminiQuotaExceeded) as exc:

        service.embed("Test")

    assert exc.value.operation == "embed"

    assert embed.call_count == 1


def test_generation_invalid_request_not_retried():

    service = make_gemini_service()

    generate = service.client.models.generate_content

    generate.side_effect = make_api_error(
        400, "INVALID_ARGUMENT"
    )

    with patch("backend.ai.gemini.time.sleep") as sleep:

        with pytest.raises(errors.ClientError):

            service.generate_text("Test")

        sleep.assert_not_called()

    assert generate.call_count == 1


def test_embedding_invalid_request():

    service = make_embedding_service()

    embed = service.client.models.embed_content

    embed.side_effect = make_api_error(
        400, "INVALID_ARGUMENT"
    )

    with pytest.raises(errors.ClientError):

        service.embed("Test")

    assert embed.call_count == 1


def test_quota_exception_operation():

    error = GeminiQuotaExceeded(
        operation="generate_text"
    )

    assert error.operation == "generate_text"

    assert isinstance(error, RuntimeError)

    assert "generate_text" in str(error)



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



@pytest.fixture(autouse=True)
def isolate_cooldown(monkeypatch):

    for module in (
        "backend.ai.gemini",
        "backend.ai.embeddings"
    ):

        monkeypatch.setattr(
            f"{module}.ensure_operation_available",
            lambda operation: None
        )

        monkeypatch.setattr(
            f"{module}.block_operation",
            lambda operation: "2026-12-10T18:00:00+00:00"
        )
