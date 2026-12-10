import os
import pytest
from unittest.mock import Mock, patch
from google.genai import errors
from backend.ai import embeddings, gemini
from backend.ai.gemini import GeminiService


@pytest.mark.parametrize("module", [gemini, embeddings])
def test_loads_project_env_outside_current_directory(module, monkeypatch, tmp_path):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "TECHWATCH_TEST_CONFIG=from-project-env\n",
        encoding="utf-8",
    )
    other_directory = tmp_path / "other"
    other_directory.mkdir()

    monkeypatch.setattr(module, "PROJECT_ROOT", project_root)
    monkeypatch.chdir(other_directory)
    monkeypatch.delenv("TECHWATCH_TEST_CONFIG", raising=False)

    module._load_project_env()

    assert os.environ["TECHWATCH_TEST_CONFIG"] == "from-project-env"


@pytest.mark.parametrize("module", [gemini, embeddings])
def test_system_environment_takes_priority_over_project_env(
    module, monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "TECHWATCH_TEST_CONFIG=from-project-env\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(module, "PROJECT_ROOT", project_root)
    monkeypatch.setenv("TECHWATCH_TEST_CONFIG", "from-system-env")

    module._load_project_env()

    assert os.environ["TECHWATCH_TEST_CONFIG"] == "from-system-env"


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
