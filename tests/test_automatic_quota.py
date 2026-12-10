from unittest.mock import Mock

import pytest

from backend.integration import automatic_analysis


BLOCKED_UNTIL = "2026-12-10T15:00:00+00:00"


def make_result(quota=False, operation=None):

    return {
        "total_articles": 116,
        "processed": 1,
        "analyzed": 0 if quota else 1,
        "indexed": 0 if quota else 1,
        "skipped": 0,
        "failed": 1 if quota else 0,
        "quota_exceeded": quota,
        "quota_operation": operation
    }


@pytest.fixture
def dependencies(monkeypatch):

    pipeline = Mock()

    pipeline.run.return_value = make_result()

    read_blocks = Mock(return_value={})

    write_block = Mock(
        return_value=BLOCKED_UNTIL
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_auto_analysis_limit",
        lambda: 3
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_active_blocks",
        read_blocks
    )

    monkeypatch.setattr(
        automatic_analysis,
        "block_operation",
        write_block
    )

    return pipeline, read_blocks, write_block


def test_automatic_analysis_without_block(
    dependencies
):

    pipeline, read_blocks, write_block = dependencies

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    pipeline.run.assert_called_once_with(limit=3)

    assert result["cooldown_active"] is False

    assert result["blocked_operations"] == {}

    write_block.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_active_block_prevents_analysis(
    dependencies, operation
):

    pipeline, read_blocks, write_block = dependencies

    read_blocks.return_value = {
        operation: BLOCKED_UNTIL
    }

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert result["cooldown_active"] is True

    assert result["quota_exceeded"] is True

    assert result["processed"] == 0

    assert result["failed"] == 0

    assert result["blocked_operations"] == {
        operation: BLOCKED_UNTIL
    }

    pipeline.run.assert_not_called()

    write_block.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_quota_error_creates_block(
    dependencies, operation
):

    pipeline, read_blocks, write_block = dependencies

    pipeline.run.return_value = make_result(
        quota=True,
        operation=operation
    )

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    write_block.assert_called_once_with(operation)

    assert result["cooldown_active"] is True

    assert result["quota_exceeded"] is True

    assert result["blocked_operations"] == {
        operation: BLOCKED_UNTIL
    }


def test_resume_after_block_expiration(
    dependencies
):

    pipeline, read_blocks, write_block = dependencies

    read_blocks.side_effect = [
        {"generate_text": BLOCKED_UNTIL},
        {}
    ]

    first = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert first["cooldown_active"] is True

    pipeline.run.assert_not_called()

    second = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert second["cooldown_active"] is False

    assert second["indexed"] == 1

    pipeline.run.assert_called_once_with(limit=3)


def test_block_does_not_create_pipeline(
    dependencies, monkeypatch
):

    pipeline, read_blocks, write_block = dependencies

    read_blocks.return_value = {
        "generate_text": BLOCKED_UNTIL
    }

    constructor = Mock()

    monkeypatch.setattr(
        automatic_analysis,
        "ArticlePipeline",
        constructor
    )

    result = automatic_analysis.run_automatic_analysis()

    assert result["cooldown_active"] is True

    constructor.assert_not_called()



@pytest.fixture(autouse=True)
def isolate_daily_usage(monkeypatch):

    from backend.integration import automatic_analysis

    monkeypatch.setattr(
        automatic_analysis,
        "get_daily_usage",
        lambda: {
            "operations": {
                "generate_text": {
                    "remaining": 100
                },
                "embed": {
                    "remaining": 100
                }
            }
        }
    )
