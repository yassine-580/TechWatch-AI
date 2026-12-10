"""Tests for scheduled RSS collection and automatic AI."""

from unittest.mock import Mock

import pytest

from backend.automation import scheduler
from backend.integration import automatic_analysis


FEEDS = (
    "https://example.invalid/rss",
)


@pytest.fixture
def ingestion(monkeypatch):

    service = Mock(
        return_value={
            "collected_count": 5,
            "stored_count": 3,
        }
    )

    monkeypatch.setattr(
        scheduler,
        "collect_and_store_articles",
        service,
    )

    return service


@pytest.fixture
def ai_service(monkeypatch):

    service = Mock(
        return_value={
            "processed": 3,
            "analyzed": 3,
            "indexed": 3,
            "failed": 0,
            "quota_exceeded": False,
            "budget_exceeded": False,
        }
    )

    monkeypatch.setattr(
        scheduler,
        "run_automatic_analysis",
        service,
    )

    return service


def test_disabled_analysis_only_collects(
    ingestion, ai_service
):

    result = scheduler.run_scheduled_collection(
        FEEDS,
        False,
    )

    ingestion.assert_called_once_with(FEEDS)
    ai_service.assert_not_called()

    assert result == ingestion.return_value


def test_enabled_analysis_runs_after_ingestion(
    ingestion, ai_service
):

    events = []

    def collect(feed_urls):

        events.append("collection")

        assert feed_urls == FEEDS

        return {
            "collected_count": 5,
            "stored_count": 3,
        }

    def analyze():

        events.append("analysis")

        return ai_service.return_value

    ingestion.side_effect = collect
    ai_service.side_effect = analyze

    result = scheduler.run_scheduled_collection(
        FEEDS,
        True,
    )

    assert events == [
        "collection",
        "analysis",
    ]

    ingestion.assert_called_once()
    ai_service.assert_called_once_with()

    assert result == {
        "collected_count": 5,
        "stored_count": 3,
    }


def test_analysis_runs_without_new_articles(
    ingestion, ai_service
):

    ingestion.return_value = {
        "collected_count": 5,
        "stored_count": 0,
    }

    scheduler.run_scheduled_collection(
        FEEDS,
        True,
    )

    ai_service.assert_called_once_with()


def test_ingestion_failure_prevents_analysis(
    ingestion, ai_service
):

    ingestion.side_effect = RuntimeError(
        "Simulated ingestion failure"
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated ingestion failure",
    ):

        scheduler.run_scheduled_collection(
            FEEDS,
            True,
        )

    ai_service.assert_not_called()


def test_analysis_failure_preserves_ingestion(
    ingestion, ai_service, caplog
):

    ai_service.side_effect = RuntimeError(
        "Simulated analysis failure"
    )

    result = scheduler.run_scheduled_collection(
        FEEDS,
        True,
    )

    assert result == ingestion.return_value

    assert (
        "Scheduled AI analysis failed"
        in caplog.text
    )


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"],
)
def test_scheduled_analysis_respects_cooldown(
    monkeypatch, ingestion, operation
):

    pipeline_factory = Mock()

    monkeypatch.setattr(
        automatic_analysis,
        "get_auto_analysis_limit",
        lambda: 3,
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_active_blocks",
        lambda: {
            operation:
            "2099-01-01T00:00:00+00:00"
        },
    )

    monkeypatch.setattr(
        automatic_analysis,
        "ArticlePipeline",
        pipeline_factory,
    )

    usage = Mock()

    monkeypatch.setattr(
        automatic_analysis,
        "get_daily_usage",
        usage,
    )

    result = scheduler.run_scheduled_collection(
        FEEDS,
        True,
    )

    assert result == ingestion.return_value

    pipeline_factory.assert_not_called()
    usage.assert_not_called()


@pytest.mark.parametrize(
    "operation",
    ["generate_text", "embed"],
)
def test_scheduled_analysis_respects_daily_budget(
    monkeypatch, ingestion, operation
):

    pipeline_factory = Mock()

    monkeypatch.setattr(
        automatic_analysis,
        "get_auto_analysis_limit",
        lambda: 3,
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_active_blocks",
        lambda: {},
    )

    operations = {
        "generate_text": {
            "limit": 100,
            "used": 0,
            "remaining": 100,
        },
        "embed": {
            "limit": 100,
            "used": 0,
            "remaining": 100,
        },
    }

    operations[operation] = {
        "limit": 100,
        "used": 100,
        "remaining": 0,
    }

    monkeypatch.setattr(
        automatic_analysis,
        "get_daily_usage",
        lambda: {
            "operations": operations,
        },
    )

    monkeypatch.setattr(
        automatic_analysis,
        "ArticlePipeline",
        pipeline_factory,
    )

    result = scheduler.run_scheduled_collection(
        FEEDS,
        True,
    )

    assert result == ingestion.return_value

    pipeline_factory.assert_not_called()


def test_scheduled_analysis_uses_configured_limit(
    monkeypatch, ingestion
):

    monkeypatch.setattr(
        automatic_analysis,
        "get_auto_analysis_limit",
        lambda: 3,
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_active_blocks",
        lambda: {},
    )

    monkeypatch.setattr(
        automatic_analysis,
        "get_daily_usage",
        lambda: {
            "operations": {
                "generate_text": {
                    "remaining": 100,
                },
                "embed": {
                    "remaining": 100,
                },
            },
        },
    )

    pipeline = Mock()

    pipeline.run.return_value = {
        "total_articles": 10,
        "processed": 3,
        "analyzed": 3,
        "indexed": 3,
        "skipped": 0,
        "failed": 0,
        "quota_exceeded": False,
        "budget_exceeded": False,
    }

    factory = Mock(return_value=pipeline)

    monkeypatch.setattr(
        automatic_analysis,
        "ArticlePipeline",
        factory,
    )

    scheduler.run_scheduled_collection(
        FEEDS,
        True,
    )

    factory.assert_called_once_with()

    pipeline.run.assert_called_once_with(
        limit=3,
    )


def test_scheduler_reads_ai_activation(
    monkeypatch
):

    monkeypatch.setattr(
        scheduler,
        "load_dotenv",
        lambda *args, **kwargs: None,
    )

    monkeypatch.setattr(
        scheduler,
        "dotenv_values",
        lambda *args, **kwargs: {},
    )

    monkeypatch.setattr(
        scheduler,
        "get_report_config",
        lambda **kwargs: {
            "schedule_enabled": False,
            "schedule_day_of_week": "mon",
            "schedule_hour": 8,
            "schedule_minute": 0,
        },
    )

    monkeypatch.setenv(
        "RSS_FEED_URLS",
        FEEDS[0],
    )

    monkeypatch.setenv(
        "RSS_COLLECTION_INTERVAL_MINUTES",
        "60",
    )

    monkeypatch.setenv(
        "AI_AUTO_ANALYSIS_ENABLED",
        "true",
    )

    config = scheduler.get_scheduler_config()

    assert config.ai_auto_analysis_enabled is True


def test_scheduler_preserves_both_jobs(
    monkeypatch
):

    config = scheduler.SchedulerConfig(
        feed_urls=FEEDS,
        interval_minutes=60,
        report_enabled=True,
        report_day_of_week="mon",
        report_hour=8,
        report_minute=0,
        ai_auto_analysis_enabled=True,
    )

    monkeypatch.setattr(
        scheduler,
        "get_scheduler_config",
        lambda: config,
    )

    instance = Mock()
    instance.running = False

    factory = Mock(return_value=instance)

    monkeypatch.setattr(
        scheduler,
        "BackgroundScheduler",
        factory,
    )

    monkeypatch.setattr(
        scheduler,
        "_scheduler",
        None,
    )

    try:

        scheduler.start_scheduler()

        jobs = {
            call.kwargs["id"]: call
            for call in instance.add_job.call_args_list
        }

        assert set(jobs) == {
            "rss_collection",
            "weekly_report",
        }

        rss_job = jobs["rss_collection"]

        assert (
            rss_job.args[0]
            is scheduler.run_scheduled_collection
        )

        assert rss_job.kwargs["args"] == [
            FEEDS,
            True,
        ]

        assert rss_job.kwargs["max_instances"] == 1
        assert rss_job.kwargs["coalesce"] is True

        weekly_job = jobs["weekly_report"]

        assert (
            weekly_job.args[0]
            is scheduler.run_scheduled_weekly_report
        )

        assert weekly_job.kwargs["max_instances"] == 1
        assert weekly_job.kwargs["coalesce"] is True

        instance.start.assert_called_once_with()

    finally:

        scheduler.stop_scheduler()
