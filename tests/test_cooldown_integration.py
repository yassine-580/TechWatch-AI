from datetime import datetime, timezone, timedelta
from unittest.mock import Mock

import pytest

from google.genai import errors

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend.database import database as db

from backend.ai import quota_guard, quota_budget

from backend.ai.gemini import GeminiService
from backend.ai.embeddings import EmbeddingService

from backend.ai.exceptions import (
    GeminiQuotaExceeded,
    GeminiCooldownActive
)

from backend.integration import automatic_analysis


NOW = datetime(
    2026, 12, 10, 12, 0,
    tzinfo=timezone.utc
)


@pytest.fixture(autouse=True)
def temporary_database(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'cooldown.db'}"
    )

    monkeypatch.setattr(
        db, "engine", engine
    )

    monkeypatch.setattr(
        db,
        "SessionLocal",
        sessionmaker(bind=engine)
    )

    monkeypatch.setattr(
        quota_guard,
        "load_dotenv",
        lambda: None
    )

    monkeypatch.setattr(
        quota_budget,
        "load_dotenv",
        lambda: None
    )

    monkeypatch.setenv(
        "GEMINI_QUOTA_COOLDOWN_MINUTES",
        "60"
    )

    monkeypatch.setenv(
        "GEMINI_DAILY_GENERATION_BUDGET",
        "100"
    )

    monkeypatch.setenv(
        "GEMINI_DAILY_EMBEDDING_BUDGET",
        "100"
    )

    original_utc_now = quota_guard.utc_now

    def fixed_utc_now(now=None):

        return original_utc_now(
            NOW if now is None else now
        )

    monkeypatch.setattr(
        quota_guard,
        "utc_now",
        fixed_utc_now
    )

    monkeypatch.setattr(
        quota_budget,
        "utc_now",
        fixed_utc_now
    )

    db.initialize_database()

    yield

    engine.dispose()


def make_service(operation):

    if operation == "generate_text":

        service = GeminiService.__new__(
            GeminiService
        )

        service.model = "test-model"

        service.client = Mock()

        target = (
            service.client.models.generate_content
        )

        target.return_value = Mock(
            text="Reponse de test"
        )

        return service.generate_text, target

    service = EmbeddingService.__new__(
        EmbeddingService
    )

    service.model = "test-embedding"

    service.client = Mock()

    target = service.client.models.embed_content

    target.return_value = Mock(
        embeddings=[
            Mock(values=[0.1, 0.2, 0.3])
        ]
    )

    return service.embed, target


def make_quota_error():

    return errors.ClientError(
        429,
        {
            "error": {
                "code": 429,
                "message": "Quota exceeded",
                "status": "RESOURCE_EXHAUSTED"
            }
        }
    )


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_active_block_prevents_call(operation):

    quota_guard.block_operation(operation)

    execute, target = make_service(operation)

    with pytest.raises(
        GeminiCooldownActive
    ) as exc:

        execute("Test")

    assert exc.value.operation == operation

    assert exc.value.blocked_until == (
        "2026-12-10T13:00:00+00:00"
    )

    target.assert_not_called()

    usage = quota_budget.get_daily_usage()

    assert usage["operations"][operation]["used"] == 0


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_google_429_creates_persistent_block(
    operation
):

    execute, target = make_service(operation)

    target.side_effect = make_quota_error()

    with pytest.raises(GeminiQuotaExceeded):

        execute("Test")

    target.assert_called_once()

    blocks = quota_guard.get_active_blocks()

    assert blocks[operation] == (
        "2026-12-10T13:00:00+00:00"
    )

    usage = quota_budget.get_daily_usage()

    assert usage["operations"][operation]["used"] == 1

    second_execute, second_target = make_service(
        operation
    )

    with pytest.raises(GeminiCooldownActive):

        second_execute("Second test")

    second_target.assert_not_called()

    usage = quota_budget.get_daily_usage()

    assert usage["operations"][operation]["used"] == 1


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_expired_block_allows_call(operation):

    quota_guard.block_operation(
        operation,
        now=NOW - timedelta(minutes=60)
    )

    execute, target = make_service(operation)

    result = execute("Test")

    assert result

    target.assert_called_once()

    assert quota_guard.get_active_blocks() == {}

    usage = quota_budget.get_daily_usage()

    assert usage["operations"][operation]["used"] == 1


@pytest.mark.parametrize(
    "blocked_operation, allowed_operation",
    [
        ("generate_text", "embed"),
        ("embed", "generate_text")
    ]
)
def test_independent_operation_blocks(
    blocked_operation,
    allowed_operation
):

    quota_guard.block_operation(
        blocked_operation
    )

    execute, target = make_service(
        allowed_operation
    )

    assert execute("Test")

    target.assert_called_once()

    usage = quota_budget.get_daily_usage()

    assert (
        usage["operations"][allowed_operation]["used"]
        == 1
    )

    assert (
        usage["operations"][blocked_operation]["used"]
        == 0
    )


def test_repeated_block_does_not_extend_cooldown():

    original = quota_guard.block_operation(
        "generate_text",
        now=NOW - timedelta(minutes=30)
    )

    execute, target = make_service(
        "generate_text"
    )

    for _ in range(3):

        with pytest.raises(GeminiCooldownActive):

            execute("Test")

    target.assert_not_called()

    assert quota_guard.get_active_blocks() == {
        "generate_text": original
    }


def test_automatic_cycle_preserves_existing_block(
    monkeypatch
):

    monkeypatch.setattr(
        automatic_analysis,
        "get_auto_analysis_limit",
        lambda: 3
    )

    pipeline = Mock()

    original = "2026-12-10T12:30:00+00:00"

    def run(limit):

        quota_guard.block_operation(
            "generate_text",
            now=NOW - timedelta(minutes=30)
        )

        return {
            "total_articles": 3,
            "processed": 1,
            "analyzed": 0,
            "indexed": 0,
            "skipped": 0,
            "failed": 1,
            "quota_exceeded": True,
            "quota_operation": "generate_text"
        }

    pipeline.run.side_effect = run

    block = Mock()

    monkeypatch.setattr(
        automatic_analysis,
        "block_operation",
        block
    )

    result = (
        automatic_analysis.run_automatic_analysis(
            pipeline
        )
    )

    block.assert_not_called()

    assert result["cooldown_active"] is True

    assert result["blocked_operations"] == {
        "generate_text": original
    }

    assert quota_guard.get_active_blocks() == {
        "generate_text": original
    }
