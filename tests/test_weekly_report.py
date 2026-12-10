import smtplib
import threading
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from backend.database.analysis_store import save_analysis
from backend.database import sent_articles
from backend.integration import report_data, weekly_report
from backend.reports import email_sender, pdf_generator


def _report_settings():
    return {
        "min_score": 60,
        "limit": 10,
        "lookback_days": 7,
        "exclude_sent": True,
        "schedule_enabled": False,
        "schedule_day_of_week": "mon",
        "schedule_hour": 8,
        "schedule_minute": 0,
    }


@pytest.fixture
def report_environment(isolated_database, monkeypatch, tmp_path):
    isolated_database.initialize_database()
    now = datetime.now(timezone.utc).isoformat()
    isolated_database.save_articles(
        [
            {
                "title": "Synthetic selected article one",
                "link": "https://example.invalid/one",
                "source": "Synthetic source",
                "published": now,
                "content": "RAW_CONTENT_SENTINEL_ONE",
            },
            {
                "title": "Synthetic selected article two",
                "link": "https://example.invalid/two",
                "source": "Synthetic source",
                "published": now,
                "content": "RAW_CONTENT_SENTINEL_TWO",
            },
        ]
    )
    articles = isolated_database.get_articles()
    for article, score in zip(articles, (91, 76)):
        save_analysis(
            article.id,
            {
                "summary": f"Synthetic summary for {article.id}",
                "category": "Synthetic category",
                "keywords": ["synthetic", "test"],
                "score": score,
                "score_details": {},
            },
        )

    monkeypatch.setattr(report_data, "get_report_config", _report_settings)
    monkeypatch.setattr(
        email_sender,
        "get_email_config",
        lambda: email_sender.EmailConfig(
            host="smtp.invalid",
            port=2525,
            sender="sender@example.invalid",
            password="synthetic-password",
            recipient="recipient@example.invalid",
        ),
    )

    smtp_context = MagicMock()
    smtp_context.__exit__.return_value = False
    smtp_client = smtp_context.__enter__.return_value
    monkeypatch.setattr(
        email_sender.smtplib,
        "SMTP",
        MagicMock(return_value=smtp_context),
    )
    return {
        "database": isolated_database,
        "articles": articles,
        "output_dir": tmp_path / "reports",
        "smtp_context": smtp_context,
        "smtp_client": smtp_client,
    }


def test_success_sends_selected_pdf_then_records_history(report_environment, monkeypatch):
    events = []
    original_prepare = report_data.prepare_report_data
    expected_selection = original_prepare()["articles"]
    original_generate = pdf_generator.generate_pdf_report
    original_mark = sent_articles.mark_articles_as_sent

    def record_selection(*args, **kwargs):
        events.append("selection")
        return original_prepare(*args, **kwargs)

    def capture_pdf(articles, output_dir=None):
        events.append("pdf")
        assert articles == expected_selection
        return original_generate(articles, output_dir=output_dir)

    def record_send(message):
        events.append("smtp")
        return None

    def record_history(article_ids):
        events.append("history")
        return original_mark(article_ids)

    monkeypatch.setattr(report_data, "prepare_report_data", record_selection)
    monkeypatch.setattr(pdf_generator, "generate_pdf_report", capture_pdf)
    report_environment["smtp_client"].send_message.side_effect = record_send
    monkeypatch.setattr(sent_articles, "mark_articles_as_sent", record_history)

    result = weekly_report.run_weekly_report(report_environment["output_dir"])

    assert result.status == "sent"
    assert result.article_ids == tuple(article["id"] for article in expected_selection)
    assert result.pdf_path.is_file()
    assert events == ["selection", "pdf", "smtp", "history"]
    assert sent_articles.get_sent_article_ids() == set(result.article_ids)
    assert report_data.prepare_report_data()["articles"] == []
    attachment = list(
        report_environment["smtp_client"].send_message.call_args.args[0].iter_attachments()
    )
    assert attachment[0].get_payload(decode=True) == result.pdf_path.read_bytes()
    assert b"RAW_CONTENT_SENTINEL" not in result.pdf_path.read_bytes()


def test_smtp_failure_does_not_record_or_exclude_articles(report_environment):
    report_environment["smtp_client"].send_message.side_effect = smtplib.SMTPException(
        "synthetic SMTP failure"
    )

    with pytest.raises(weekly_report.WeeklyReportSMTPError):
        weekly_report.run_weekly_report(report_environment["output_dir"])

    assert sent_articles.get_sent_article_ids() == set()
    assert len(report_data.prepare_report_data()["articles"]) == 2


def test_pdf_failure_prevents_smtp_and_history(report_environment, monkeypatch):
    generator = MagicMock(side_effect=OSError("synthetic PDF failure"))
    monkeypatch.setattr(pdf_generator, "generate_pdf_report", generator)

    with pytest.raises(weekly_report.WeeklyReportPDFError):
        weekly_report.run_weekly_report(report_environment["output_dir"])

    generator.assert_called_once()
    email_sender.smtplib.SMTP.assert_not_called()
    assert sent_articles.get_sent_article_ids() == set()


def test_empty_report_skips_pdf_smtp_and_history(report_environment, monkeypatch):
    monkeypatch.setattr(
        report_data,
        "get_catalog",
        lambda: {"total_articles": 0, "analyzed_articles": 0, "articles": []},
    )
    generator = MagicMock()
    smtp = MagicMock()
    marker = MagicMock()
    monkeypatch.setattr(pdf_generator, "generate_pdf_report", generator)
    monkeypatch.setattr(email_sender.smtplib, "SMTP", smtp)
    monkeypatch.setattr(sent_articles, "mark_articles_as_sent", marker)

    result = weekly_report.run_weekly_report(report_environment["output_dir"])

    assert result.status == "empty"
    generator.assert_not_called()
    smtp.assert_not_called()
    marker.assert_not_called()


def test_history_failure_after_smtp_is_reported_as_incomplete(
    report_environment, monkeypatch, caplog
):
    monkeypatch.setattr(
        sent_articles,
        "mark_articles_as_sent",
        MagicMock(side_effect=RuntimeError("synthetic SQLite failure")),
    )

    with pytest.raises(weekly_report.WeeklyReportHistoryError) as error:
        weekly_report.run_weekly_report(report_environment["output_dir"])

    assert error.value.email_sent is True
    assert error.value.article_ids == (1, 2)
    report_environment["smtp_client"].send_message.assert_called_once()
    assert "Bulletin hebdomadaire terminé" not in caplog.text
    assert sent_articles.get_sent_article_ids() == set()


def test_concurrent_run_is_rejected(report_environment, monkeypatch):
    entered = threading.Event()
    release = threading.Event()
    original_prepare = report_data.prepare_report_data

    def blocking_prepare():
        entered.set()
        assert release.wait(timeout=5)
        return original_prepare()

    monkeypatch.setattr(report_data, "prepare_report_data", blocking_prepare)
    monkeypatch.setattr(
        pdf_generator,
        "generate_pdf_report",
        lambda articles, output_dir=None: report_environment["output_dir"] / "synthetic.pdf",
    )
    monkeypatch.setattr(email_sender, "send_report_email", lambda pdf_path: pdf_path)
    monkeypatch.setattr(sent_articles, "mark_articles_as_sent", lambda ids: len(ids))

    first_result = []
    first_error = []

    def first_run():
        try:
            first_result.append(weekly_report.run_weekly_report())
        except Exception as error:  # surfaced to the parent test thread
            first_error.append(error)

    worker = threading.Thread(target=first_run)
    worker.start()
    assert entered.wait(timeout=5)
    with pytest.raises(weekly_report.WeeklyReportAlreadyRunning):
        weekly_report.run_weekly_report()
    release.set()
    worker.join(timeout=5)

    assert not worker.is_alive()
    assert first_error == []
    assert len(first_result) == 1


def test_real_weekly_scheduler_executes_complete_report(
    report_environment, monkeypatch
):
    """Run a scheduled PDF/SMTP/history cycle with isolated storage."""

    import logging
    import os

    from datetime import timedelta
    from threading import Event
    from unittest.mock import Mock

    from apscheduler.events import (
        EVENT_JOB_EXECUTED,
        EVENT_JOB_ERROR,
        EVENT_JOB_MISSED,
    )
    from apscheduler.triggers.cron import CronTrigger
    from fastapi.testclient import TestClient

    from backend import main
    from backend.automation import scheduler

    config = scheduler.SchedulerConfig(
        feed_urls=(),
        interval_minutes=60,
        report_enabled=True,
        report_day_of_week="mon",
        report_hour=8,
        report_minute=0,
        ai_auto_analysis_enabled=False,
    )

    monkeypatch.setattr(
        scheduler,
        "get_scheduler_config",
        lambda: config,
    )

    ingestion = Mock()
    analysis = Mock()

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

    expected = report_data.prepare_report_data()

    expected_ids = tuple(
        article["id"]
        for article in expected["articles"]
    )

    assert len(expected_ids) == 2
    assert len(expected_ids) <= 10

    assert sent_articles.get_sent_article_ids() == set()

    original_run = weekly_report.run_weekly_report

    process_ids = []

    def run_isolated_report():
        process_ids.append(os.getpid())

        return original_run(
            output_dir=report_environment["output_dir"]
        )

    monkeypatch.setattr(
        scheduler,
        "run_weekly_report",
        run_isolated_report,
    )

    events = []
    completed = Event()

    def listener(event):
        if event.job_id == "weekly_report":
            events.append(event)
            completed.set()

    logger = logging.getLogger(
        "backend.automation.scheduler"
    )

    previous_level = logger.level
    previous_parent = logger.parent

    scheduler.stop_scheduler()

    try:

        with TestClient(
            main.app,
            client=("127.0.0.1", 50000),
        ) as client:

            instance = scheduler._scheduler

            assert instance is not None
            assert instance.running

            job = instance.get_job("weekly_report")

            assert job is not None
            assert isinstance(job.trigger, CronTrigger)

            assert str(job.trigger.timezone) == "UTC"
            assert instance.get_job("rss_collection") is None

            instance.add_listener(
                listener,
                EVENT_JOB_EXECUTED
                | EVENT_JOB_ERROR
                | EVENT_JOB_MISSED,
            )

            instance.modify_job(
                "weekly_report",
                misfire_grace_time=60,
            )

            instance.reschedule_job(
                "weekly_report",
                trigger="date",
                run_date=(
                    datetime.now(timezone.utc)
                    + timedelta(seconds=2)
                ),
            )

            assert completed.wait(timeout=30)

            assert len(events) == 1

            assert events[0].code == EVENT_JOB_EXECUTED, (
                str(getattr(events[0], "exception", None))
            )

            result = events[0].retval

            assert result.status == "sent"
            assert result.article_ids == expected_ids
            assert result.pdf_path.is_file()

            assert result.pdf_path.read_bytes().startswith(
                b"%PDF-"
            )

            assert process_ids == [os.getpid()]

            smtp_client = report_environment["smtp_client"]

            smtp_client.send_message.assert_called_once()

            message = smtp_client.send_message.call_args.args[0]

            attachments = list(message.iter_attachments())

            assert len(attachments) == 1

            assert attachments[0].get_payload(
                decode=True
            ) == result.pdf_path.read_bytes()

            assert sent_articles.get_sent_article_ids() == set(
                expected_ids
            )

            assert report_data.prepare_report_data()[
                "articles"
            ] == []

            assert client.get("/health").status_code == 200

            ingestion.assert_not_called()
            analysis.assert_not_called()

        assert not instance.running
        assert scheduler._scheduler is None

    finally:

        scheduler.stop_scheduler()

        logger.setLevel(previous_level)
        logger.parent = previous_parent
