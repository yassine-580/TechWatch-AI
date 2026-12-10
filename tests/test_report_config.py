
import pytest

from backend.integration import report_config


@pytest.fixture(autouse=True)
def isolate_report_environment(monkeypatch):
    # Accepte les arguments transmis par report_config.load_dotenv()
    monkeypatch.setattr(
        report_config,
        "load_dotenv",
        lambda *args, **kwargs: False,
    )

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


def test_report_config_defaults_to_safe_weekly_settings():
    config = report_config.get_report_config()

    assert config["min_score"] == 60
    assert config["limit"] == 10
    assert config["lookback_days"] == 7
    assert config["exclude_sent"] is True
    assert config["schedule_enabled"] is False
    assert config["schedule_day_of_week"] == "mon"
    assert config["schedule_hour"] == 8
    assert config["schedule_minute"] == 0


@pytest.mark.parametrize("value", ["11", "100"])
def test_report_config_rejects_limit_above_ten(monkeypatch, value):
    monkeypatch.setenv("REPORT_MAX_ARTICLES", value)

    with pytest.raises(ValueError):
        report_config.get_report_config()


def test_report_config_reads_weekly_schedule(monkeypatch):
    monkeypatch.setenv("REPORT_SCHEDULE_ENABLED", "true")
    monkeypatch.setenv("REPORT_SCHEDULE_DAY_OF_WEEK", "fri")
    monkeypatch.setenv("REPORT_SCHEDULE_HOUR", "17")
    monkeypatch.setenv("REPORT_SCHEDULE_MINUTE", "35")

    config = report_config.get_report_config()

    assert config["schedule_enabled"] is True
    assert config["schedule_day_of_week"] == "fri"
    assert config["schedule_hour"] == 17
    assert config["schedule_minute"] == 35
