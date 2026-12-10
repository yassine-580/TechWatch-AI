"""Integration tests for the FastAPI scheduler lifecycle."""

import logging
import os

from datetime import datetime, timedelta, timezone
from threading import Event
from unittest.mock import Mock

import pytest

from apscheduler.events import (
    EVENT_JOB_EXECUTED,
    EVENT_JOB_ERROR,
    EVENT_JOB_MISSED,
)

from fastapi.testclient import TestClient

from backend import main
from backend.automation import scheduler


@pytest.fixture
def isolated_scheduler(monkeypatch):

    logger = logging.getLogger(
        "backend.automation.scheduler"
    )

    previous_level = logger.level
    previous_parent = logger.parent

    scheduler.stop_scheduler()

    config = scheduler.SchedulerConfig(
        feed_urls=("https://example.invalid/rss",),
        interval_minutes=60,
        report_enabled=False,
        ai_auto_analysis_enabled=True,
    )

    monkeypatch.setattr(
        scheduler,
        "get_scheduler_config",
        lambda: config,
    )

    ingestion = Mock(
        return_value={
            "collected_count": 2,
            "stored_count": 1,
        }
    )

    analysis = Mock(
        return_value={
            "processed": 1,
            "analyzed": 1,
            "indexed": 1,
            "failed": 0,
            "quota_exceeded": False,
            "budget_exceeded": False,
        }
    )

    weekly_report = Mock()

    monkeypatch.setattr(
        scheduler,
        "collect_and_store_articles",
        ingestion,
    )

    monkeypatch.setattr(
        scheduler,
        "run_automatic_analysis",
        analysis,
    )

    monkeypatch.setattr(
        scheduler,
        "run_weekly_report",
        weekly_report,
    )

    try:

        yield ingestion, analysis, weekly_report

    finally:

        scheduler.stop_scheduler()

        logger.setLevel(previous_level)
        logger.parent = previous_parent


def test_lifespan_starts_and_stops_real_scheduler(
    isolated_scheduler,
):

    ingestion, analysis, weekly_report = (
        isolated_scheduler
    )

    assert scheduler._scheduler is None

    with TestClient(
        main.app,
        client=("127.0.0.1", 50000),
    ) as client:

        instance = scheduler._scheduler

        assert instance is not None
        assert instance.running

        job = instance.get_job("rss_collection")

        assert job is not None
        assert job.args[1] is True

        assert client.get("/health").json() == {
            "status": "ok"
        }

        assert instance.get_job(
            "weekly_report"
        ) is None

    assert not instance.running
    assert scheduler._scheduler is None

    ingestion.assert_not_called()
    analysis.assert_not_called()
    weekly_report.assert_not_called()


def test_real_scheduled_job_runs_inside_api_process(
    isolated_scheduler,
):

    ingestion, analysis, weekly_report = (
        isolated_scheduler
    )

    calls = []
    events = []
    completed = Event()

    process_id = os.getpid()

    def collect(feed_urls):

        calls.append(("rss", os.getpid()))

        return ingestion.return_value

    def analyze():

        calls.append(("ai", os.getpid()))

        return analysis.return_value

    ingestion.side_effect = collect
    analysis.side_effect = analyze

    def listener(event):

        if event.job_id == "rss_collection":

            events.append(event)
            completed.set()

    with TestClient(
        main.app,
        client=("127.0.0.1", 50000),
    ) as client:

        instance = scheduler._scheduler

        assert instance is not None
        assert instance.running

        instance.add_listener(
            listener,
            EVENT_JOB_EXECUTED
            | EVENT_JOB_ERROR
            | EVENT_JOB_MISSED,
        )

        instance.modify_job(
            "rss_collection",
            misfire_grace_time=30,
        )

        instance.reschedule_job(
            "rss_collection",
            trigger="date",
            run_date=(
                datetime.now(timezone.utc)
                + timedelta(seconds=1)
            ),
        )

        assert completed.wait(timeout=30)

        assert len(events) == 1

        assert events[0].code == EVENT_JOB_EXECUTED

        assert events[0].retval == {
            "collected_count": 2,
            "stored_count": 1,
        }

        assert calls == [
            ("rss", process_id),
            ("ai", process_id),
        ]

        assert client.get("/health").status_code == 200

        ingestion.assert_called_once_with(
            ("https://example.invalid/rss",)
        )

        analysis.assert_called_once_with()
        weekly_report.assert_not_called()

    assert scheduler._scheduler is None
    assert not instance.running


def test_scheduler_logging_uses_info_level():

    logger = logging.getLogger(
        "backend.automation.scheduler"
    )

    previous_level = logger.level
    previous_parent = logger.parent

    try:

        main.configure_scheduler_logging()

        assert logger.isEnabledFor(logging.INFO)

    finally:

        logger.setLevel(previous_level)
        logger.parent = previous_parent
