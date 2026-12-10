from unittest.mock import Mock

import pytest

from backend.integration import automatic_analysis


@pytest.fixture
def dependencies(monkeypatch):

    pipeline = Mock()

    pipeline.run.return_value = {
        "total_articles": 116,
        "processed": 1,
        "analyzed": 1,
        "indexed": 1,
        "skipped": 0,
        "failed": 0,
        "quota_exceeded": False,
        "quota_operation": None,
        "budget_exceeded": False,
        "budget_operation": None
    }

    usage = {
        "operations": {
            "generate_text": {"remaining": 100},
            "embed": {"remaining": 100}
        }
    }

    monkeypatch.setattr(
        automatic_analysis,
        "get_auto_analysis_limit",
        lambda: 3
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_active_blocks",
        lambda: {}
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_daily_usage",
        lambda: usage
    )

    block = Mock()

    monkeypatch.setattr(
        automatic_analysis,
        "block_operation",
        block
    )

    return pipeline, usage, block


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"]
)
def test_exhausted_budget_prevents_cycle(
    dependencies, operation
):

    pipeline, usage, block = dependencies

    usage["operations"][operation]["remaining"] = 0

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert result["budget_exceeded"] is True
    assert result["budget_operation"] == operation
    assert result["processed"] == 0
    assert result["failed"] == 0
    assert result["quota_exceeded"] is False

    pipeline.run.assert_not_called()
    block.assert_not_called()


def test_both_budgets_exhausted(dependencies):

    pipeline, usage, block = dependencies

    for details in usage["operations"].values():

        details["remaining"] = 0

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert set(
        result["budget_blocked_operations"]
    ) == {"generate_text", "embed"}

    pipeline.run.assert_not_called()


def test_available_budget_allows_cycle(
    dependencies
):

    pipeline, usage, block = dependencies

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert result["budget_exceeded"] is False
    assert result["indexed"] == 1

    pipeline.run.assert_called_once_with(limit=3)


def test_resume_when_budget_available(
    dependencies
):

    pipeline, usage, block = dependencies

    usage["operations"]["generate_text"]["remaining"] = 0

    first = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert first["budget_exceeded"] is True

    pipeline.run.assert_not_called()

    usage["operations"]["generate_text"]["remaining"] = 100

    second = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert second["budget_exceeded"] is False

    pipeline.run.assert_called_once_with(limit=3)


def test_budget_exhausted_during_cycle(
    dependencies
):

    pipeline, usage, block = dependencies

    pipeline.run.return_value.update({
        "analyzed": 0,
        "indexed": 0,
        "failed": 1,
        "budget_exceeded": True,
        "budget_operation": "generate_text"
    })

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert result["budget_exceeded"] is True

    assert result["budget_blocked_operations"] == [
        "generate_text"
    ]

    assert result["cooldown_active"] is False

    block.assert_not_called()


def test_cooldown_has_priority(
    dependencies, monkeypatch
):

    pipeline, usage, block = dependencies

    monkeypatch.setattr(
        automatic_analysis,
        "get_active_blocks",
        lambda: {
            "embed": "2026-12-10T17:00:00+00:00"
        }
    )

    read_usage = Mock()

    monkeypatch.setattr(
        automatic_analysis,
        "get_daily_usage",
        read_usage
    )

    result = automatic_analysis.run_automatic_analysis(
        pipeline
    )

    assert result["cooldown_active"] is True
    assert result["budget_exceeded"] is False

    read_usage.assert_not_called()
    pipeline.run.assert_not_called()
