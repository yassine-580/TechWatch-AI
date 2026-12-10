import os
from datetime import timedelta
from types import SimpleNamespace

import pytest

from backend.automation import scheduler


class FakeScheduler:
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.running = False
        self.jobs = {}

    def add_job(self, func, trigger, **kwargs):
        args = kwargs.pop("args", ())
        job_id = kwargs.pop("id")
        if trigger == "interval":
            trigger = SimpleNamespace(
                interval=timedelta(minutes=kwargs.pop("minutes"))
            )
        self.jobs[job_id] = SimpleNamespace(
            func=func, args=args, trigger=trigger, options=kwargs
        )

    def get_job(self, job_id):
        return self.jobs.get(job_id)

    def start(self):
        self.running = True

    def shutdown(self, wait=True):
        self.running = False


@pytest.fixture(autouse=True)
def stop_scheduler_after_test():
    scheduler.stop_scheduler()


@pytest.fixture(autouse=True)
def isolate_report_schedule_environment(monkeypatch):
    for name in (
        "REPORT_MIN_SCORE",
        "REPORT_MAX_ARTICLES",
        "REPORT_LOOKBACK_DAYS",
        "REPORT_EXCLUDE_SENT",
        "REPORT_SCHEDULE_ENABLED",
        "REPORT_SCHEDULE_DAY_OF_WEEK",
        "REPORT_SCHEDULE_HOUR",
        "REPORT_SCHEDULE_MINUTE",
    ):
        monkeypatch.delenv(name, raising=False)
    yield
    scheduler.stop_scheduler()


def test_scheduler_config_loads_project_env_file_outside_current_directory(
    monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    env_file = project_root / ".env"
    env_file.write_text(
        "RSS_FEED_URLS=https://feeds.invalid/one,https://feeds.invalid/two,"
        "https://feeds.invalid/three\n"
        "RSS_COLLECTION_INTERVAL_MINUTES=60\n",
        encoding="utf-8",
    )
    other_directory = tmp_path / "other"
    other_directory.mkdir()

    monkeypatch.setattr(scheduler, "PROJECT_ROOT", project_root)
    monkeypatch.chdir(other_directory)
    monkeypatch.delenv("RSS_FEED_URLS", raising=False)
    monkeypatch.delenv("RSS_COLLECTION_INTERVAL_MINUTES", raising=False)

    config = scheduler.get_scheduler_config()

    assert config.feed_urls == (
        "https://feeds.invalid/one",
        "https://feeds.invalid/two",
        "https://feeds.invalid/three",
    )
    assert config.interval_minutes == 60
    assert os.environ["RSS_FEED_URLS"].count(",") == 2


def test_scheduler_config_uses_env_file_when_environment_values_are_blank(
    monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "RSS_FEED_URLS=https://feeds.invalid/one,https://feeds.invalid/two,"
        "https://feeds.invalid/three\n"
        "RSS_COLLECTION_INTERVAL_MINUTES=60\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(scheduler, "PROJECT_ROOT", project_root)
    monkeypatch.setenv("RSS_FEED_URLS", "")
    monkeypatch.setenv("RSS_COLLECTION_INTERVAL_MINUTES", "")

    config = scheduler.get_scheduler_config()

    assert len(config.feed_urls) == 3
    assert config.interval_minutes == 60


def test_scheduler_config_prefers_nonblank_system_environment(
    monkeypatch, tmp_path
):
    project_root = tmp_path / "project"
    project_root.mkdir()
    (project_root / ".env").write_text(
        "RSS_FEED_URLS=https://dotenv.invalid/one\n"
        "RSS_COLLECTION_INTERVAL_MINUTES=15\n",
        encoding="utf-8",
    )

    monkeypatch.setattr(scheduler, "PROJECT_ROOT", project_root)
    monkeypatch.setenv(
        "RSS_FEED_URLS",
        "https://system.invalid/one,https://system.invalid/two",
    )
    monkeypatch.setenv("RSS_COLLECTION_INTERVAL_MINUTES", "30")

    config = scheduler.get_scheduler_config()

    assert config.feed_urls == (
        "https://system.invalid/one",
        "https://system.invalid/two",
    )
    assert config.interval_minutes == 30


def test_scheduler_starts_once_runs_mocked_job_and_stops(monkeypatch):
    config = scheduler.SchedulerConfig(
        feed_urls=("https://feeds.invalid/rss",),
        interval_minutes=60,
    )
    monkeypatch.setattr(scheduler, "get_scheduler_config", lambda: config)
    created_schedulers = []

    def create_scheduler(**kwargs):
        instance = FakeScheduler(**kwargs)
        created_schedulers.append(instance)
        return instance

    monkeypatch.setattr(scheduler, "BackgroundScheduler", create_scheduler)

    first_scheduler = scheduler.start_scheduler()
    second_scheduler = scheduler.start_scheduler()

    assert first_scheduler is not None
    assert second_scheduler is first_scheduler
    assert len(created_schedulers) == 1
    assert first_scheduler.running

    job = first_scheduler.get_job("rss_collection")
    assert job is not None
    assert job.trigger.interval.total_seconds() == 60 * 60
    results = {"collected_count": 4, "stored_count": 2}
    calls = []

    def fake_ingestion(feed_urls):
        calls.append(feed_urls)
        return results

    monkeypatch.setattr(scheduler, "collect_and_store_articles", fake_ingestion)

    assert job.func(*job.args) == results
    assert calls == [config.feed_urls]

    scheduler.stop_scheduler()
    assert not first_scheduler.running


def test_weekly_report_schedule_uses_configured_utc_cron(monkeypatch):
    config = scheduler.SchedulerConfig(
        feed_urls=(),
        interval_minutes=60,
        report_enabled=True,
        report_day_of_week="fri",
        report_hour=17,
        report_minute=35,
    )
    monkeypatch.setattr(scheduler, "get_scheduler_config", lambda: config)
    monkeypatch.setattr(scheduler, "BackgroundScheduler", FakeScheduler)

    instance = scheduler.start_scheduler()

    assert instance.kwargs == {"timezone": "UTC"}
    job = instance.get_job("weekly_report")
    assert job is not None
    assert job.func is scheduler.run_scheduled_weekly_report
    assert "fri" in str(job.trigger)
    assert "17" in str(job.trigger)
    assert "35" in str(job.trigger)
    assert job.options["max_instances"] == 1
    assert job.options["coalesce"] is True
    assert "rss_collection" not in instance.jobs

    scheduler.stop_scheduler()


def test_scheduler_config_reads_weekly_frequency_without_loading_dotenv(monkeypatch):
    monkeypatch.setattr(scheduler, "load_dotenv", lambda *_args: None)
    monkeypatch.setattr(scheduler, "dotenv_values", lambda *_args: {})
    monkeypatch.setenv("RSS_FEED_URLS", "")
    monkeypatch.setenv("RSS_COLLECTION_INTERVAL_MINUTES", "60")
    monkeypatch.setenv("REPORT_SCHEDULE_ENABLED", "true")
    monkeypatch.setenv("REPORT_SCHEDULE_DAY_OF_WEEK", "wed")
    monkeypatch.setenv("REPORT_SCHEDULE_HOUR", "6")
    monkeypatch.setenv("REPORT_SCHEDULE_MINUTE", "15")

    config = scheduler.get_scheduler_config()

    assert config.report_enabled is True
    assert config.report_day_of_week == "wed"
    assert config.report_hour == 6
    assert config.report_minute == 15


def test_scheduled_collection_logs_and_reraises_ingestion_errors(
    monkeypatch, caplog
):
    calls = []

    def fail_ingestion(feed_urls):
        calls.append(feed_urls)
        raise RuntimeError("simulated ingestion failure")

    monkeypatch.setattr(scheduler, "collect_and_store_articles", fail_ingestion)

    with pytest.raises(RuntimeError, match="simulated ingestion failure"):
        scheduler.run_scheduled_collection(("https://feeds.invalid/rss",))

    assert calls == [("https://feeds.invalid/rss",)]
    assert "Échec de la collecte RSS planifiée." in caplog.text


def test_scheduler_does_not_start_without_feed_urls(monkeypatch):
    monkeypatch.setattr(
        scheduler,
        "get_scheduler_config",
        lambda: scheduler.SchedulerConfig(feed_urls=(), interval_minutes=60),
    )

    assert scheduler.start_scheduler() is None
