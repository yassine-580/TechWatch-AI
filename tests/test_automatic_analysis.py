from unittest.mock import Mock

import pytest

from backend.integration import automatic_analysis as auto


@pytest.fixture(autouse=True)
def isolate_env(monkeypatch):

    monkeypatch.setattr(
        auto, "load_dotenv", lambda: None
    )

    monkeypatch.delenv(
        "AI_ANALYSIS_LIMIT", raising=False
    )


def test_default_limit():

    assert auto.get_auto_analysis_limit() == 3


def test_custom_limit(monkeypatch):

    monkeypatch.setenv(
        "AI_ANALYSIS_LIMIT", "5"
    )

    assert auto.get_auto_analysis_limit() == 5


def test_invalid_limit(monkeypatch):

    monkeypatch.setenv(
        "AI_ANALYSIS_LIMIT", "invalid"
    )

    with pytest.raises(ValueError):

        auto.get_auto_analysis_limit()


def test_out_of_range_limit(monkeypatch):

    for value in ["0", "-1", "101"]:

        monkeypatch.setenv(
            "AI_ANALYSIS_LIMIT", value
        )

        with pytest.raises(ValueError):

            auto.get_auto_analysis_limit()


def test_automatic_analysis(monkeypatch):

    monkeypatch.setenv(
        "AI_ANALYSIS_LIMIT", "2"
    )

    pipeline = Mock()

    pipeline.run.return_value = {
        "total_articles": 116,
        "processed": 2,
        "analyzed": 2,
        "indexed": 2,
        "skipped": 7,
        "failed": 0
    }

    result = auto.run_automatic_analysis(
        pipeline=pipeline
    )

    pipeline.run.assert_called_once_with(
        limit=2
    )

    assert result["analyzed"] == 2
    assert result["indexed"] == 2
    assert result["failed"] == 0


@pytest.fixture(autouse=True)
def isolate_quota_guard(monkeypatch):

    from backend.integration import automatic_analysis

    monkeypatch.setattr(
        automatic_analysis,
        "get_active_blocks",
        lambda: {}
    )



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
