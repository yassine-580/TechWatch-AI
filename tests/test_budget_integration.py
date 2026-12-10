from unittest.mock import Mock, patch

import pytest

from google.genai import errors

from backend.ai.gemini import GeminiService
from backend.ai.embeddings import EmbeddingService
from backend.ai.exceptions import GeminiBudgetExceeded


def make_gemini():

    service = GeminiService.__new__(GeminiService)

    service.model = "test-model"
    service.client = Mock()

    return service


def make_embedding():

    service = EmbeddingService.__new__(
        EmbeddingService
    )

    service.model = "test-embedding-model"
    service.client = Mock()

    return service


def test_generation_reserves_budget():

    service = make_gemini()

    service.client.models.generate_content.return_value = Mock(
        text="Test valide"
    )

    with patch("backend.ai.gemini.reserve_call") as reserve:

        assert service.generate_text("Test") == "Test valide"

        reserve.assert_called_once_with(
            "generate_text"
        )


def test_generation_budget_prevents_api_call():

    service = make_gemini()

    with patch(
        "backend.ai.gemini.reserve_call",
        side_effect=GeminiBudgetExceeded("generate_text")
    ):

        with pytest.raises(GeminiBudgetExceeded):

            service.generate_text("Test")

    service.client.models.generate_content.assert_not_called()


def test_embedding_reserves_budget():

    service = make_embedding()

    service.client.models.embed_content.return_value = Mock(
        embeddings=[
            Mock(values=[0.1, 0.2, 0.3])
        ]
    )

    with patch("backend.ai.embeddings.reserve_call") as reserve:

        assert service.embed("Test") == [
            0.1, 0.2, 0.3
        ]

        reserve.assert_called_once_with("embed")


def test_embedding_budget_prevents_api_call():

    service = make_embedding()

    with patch(
        "backend.ai.embeddings.reserve_call",
        side_effect=GeminiBudgetExceeded("embed")
    ):

        with pytest.raises(GeminiBudgetExceeded):

            service.embed("Test")

    service.client.models.embed_content.assert_not_called()


def test_retry_consumes_another_budget_unit():

    service = make_gemini()

    service.client.models.generate_content.side_effect = [
        errors.ServerError(
            503,
            {
                "error": {
                    "code": 503,
                    "message": "Unavailable",
                    "status": "UNAVAILABLE"
                }
            }
        ),
        Mock(text="Succes")
    ]

    with patch("backend.ai.gemini.reserve_call") as reserve:

        with patch("backend.ai.gemini.time.sleep"):

            assert service.generate_text("Test") == "Succes"

        assert reserve.call_count == 2


def test_empty_prompt_does_not_consume_budget():

    service = make_gemini()

    with patch("backend.ai.gemini.reserve_call") as reserve:

        with pytest.raises(ValueError):

            service.generate_text(" ")

        reserve.assert_not_called()


def test_empty_embedding_does_not_consume_budget():

    service = make_embedding()

    with patch("backend.ai.embeddings.reserve_call") as reserve:

        with pytest.raises(ValueError):

            service.embed(" ")

        reserve.assert_not_called()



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
