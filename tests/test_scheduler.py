import pytest

from backend.automation import scheduler


@pytest.fixture(autouse=True)
def stop_scheduler_after_test():
    scheduler.stop_scheduler()
    yield
    scheduler.stop_scheduler()


def test_scheduler_starts_once_runs_mocked_job_and_stops(monkeypatch):
    config = scheduler.SchedulerConfig(
        feed_urls=("https://feeds.invalid/rss",),
        interval_minutes=60,
    )
    monkeypatch.setattr(scheduler, "get_scheduler_config", lambda: config)

    first_scheduler = scheduler.start_scheduler()
    second_scheduler = scheduler.start_scheduler()

    assert first_scheduler is not None
    assert second_scheduler is first_scheduler
    assert first_scheduler.running

    job = first_scheduler.get_job("rss_collection")
    assert job is not None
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


def test_scheduler_does_not_start_without_feed_urls(monkeypatch):
    monkeypatch.setattr(
        scheduler,
        "get_scheduler_config",
        lambda: scheduler.SchedulerConfig(feed_urls=(), interval_minutes=60),
    )

    assert scheduler.start_scheduler() is None
