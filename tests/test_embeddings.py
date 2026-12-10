import pytest

from unittest.mock import Mock

from backend.ai.embeddings import EmbeddingService


def create_service():

    service = EmbeddingService.__new__(EmbeddingService)

    service.model = "test-embedding-model"
    service.client = Mock()

    return service


def test_embedding_success():

    service = create_service()

    service.client.models.embed_content.return_value = Mock(
        embeddings=[Mock(values=[0.1, 0.2, 0.3])]
    )

    assert service.embed("Article de test") == [
        0.1, 0.2, 0.3
    ]


def test_empty_text():

    service = create_service()

    with pytest.raises(ValueError):
        service.embed("")

    service.client.models.embed_content.assert_not_called()


def test_missing_embedding():

    service = create_service()

    service.client.models.embed_content.return_value = Mock(
        embeddings=[]
    )

    with pytest.raises(RuntimeError):
        service.embed("Article de test")


def test_empty_vector():

    service = create_service()

    service.client.models.embed_content.return_value = Mock(
        embeddings=[Mock(values=[])]
    )

    with pytest.raises(RuntimeError):
        service.embed("Article de test")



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
