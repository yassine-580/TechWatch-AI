"""Tests de configuration du bulletin hebdomadaire."""

from unittest.mock import Mock

import pytest

from backend.integration import report_config


REPORT_ENVIRONMENT_KEYS = (
    "REPORT_MIN_SCORE",
    "REPORT_MAX_ARTICLES",
    "REPORT_LOOKBACK_DAYS",
    "REPORT_EXCLUDE_SENT",
    "REPORT_SCHEDULE_ENABLED",
    "REPORT_SCHEDULE_DAY_OF_WEEK",
    "REPORT_SCHEDULE_HOUR",
    "REPORT_SCHEDULE_MINUTE",
)


@pytest.fixture(autouse=True)
def isolate_report_environment(monkeypatch):
    """Isole les tests du fichier .env et de l'environnement reel."""

    monkeypatch.setattr(
        report_config,
        "load_dotenv",
        lambda *args, **kwargs: False,
    )

    for name in REPORT_ENVIRONMENT_KEYS:
        monkeypatch.delenv(
            name,
            raising=False,
        )


def test_default_config():

    assert report_config.get_report_config() == {
        "min_score": 60,
        "limit": 10,
        "lookback_days": 7,
        "exclude_sent": True,
        "schedule_enabled": False,
        "schedule_day_of_week": "mon",
        "schedule_hour": 8,
        "schedule_minute": 0,
    }


def test_custom_config(monkeypatch):

    monkeypatch.setenv("REPORT_MIN_SCORE", "70")
    monkeypatch.setenv("REPORT_MAX_ARTICLES", "5")
    monkeypatch.setenv("REPORT_LOOKBACK_DAYS", "14")
    monkeypatch.setenv("REPORT_EXCLUDE_SENT", "false")

    assert report_config.get_report_config() == {
        "min_score": 70,
        "limit": 5,
        "lookback_days": 14,
        "exclude_sent": False,
        "schedule_enabled": False,
        "schedule_day_of_week": "mon",
        "schedule_hour": 8,
        "schedule_minute": 0,
    }


def test_report_config_reads_weekly_schedule(monkeypatch):

    monkeypatch.setenv(
        "REPORT_SCHEDULE_ENABLED", "true"
    )

    monkeypatch.setenv(
        "REPORT_SCHEDULE_DAY_OF_WEEK", "fri"
    )

    monkeypatch.setenv(
        "REPORT_SCHEDULE_HOUR", "17"
    )

    monkeypatch.setenv(
        "REPORT_SCHEDULE_MINUTE", "35"
    )

    config = report_config.get_report_config()

    assert config["schedule_enabled"] is True
    assert config["schedule_day_of_week"] == "fri"
    assert config["schedule_hour"] == 17
    assert config["schedule_minute"] == 35


@pytest.mark.parametrize(
    "name, value",
    [
        ("REPORT_MAX_ARTICLES", "invalid"),
        ("REPORT_LOOKBACK_DAYS", "0"),
        ("REPORT_LOOKBACK_DAYS", "366"),
        ("REPORT_MIN_SCORE", "-1"),
        ("REPORT_MIN_SCORE", "101"),
        ("REPORT_MAX_ARTICLES", "0"),
        ("REPORT_EXCLUDE_SENT", "invalid"),
        ("REPORT_SCHEDULE_ENABLED", "invalid"),
        ("REPORT_SCHEDULE_DAY_OF_WEEK", "invalid"),
        ("REPORT_SCHEDULE_HOUR", "-1"),
        ("REPORT_SCHEDULE_HOUR", "24"),
        ("REPORT_SCHEDULE_HOUR", "invalid"),
        ("REPORT_SCHEDULE_MINUTE", "-1"),
        ("REPORT_SCHEDULE_MINUTE", "60"),
        ("REPORT_SCHEDULE_MINUTE", "invalid"),
    ],
)
def test_invalid_configuration(
    monkeypatch, name, value
):

    monkeypatch.setenv(name, value)

    with pytest.raises(ValueError, match=name):
        report_config.get_report_config()


@pytest.mark.parametrize(
    "value",
    ["11", "100"],
)
def test_report_max_articles_rejects_excess(
    monkeypatch, value
):

    monkeypatch.setenv(
        "REPORT_MAX_ARTICLES", value
    )

    with pytest.raises(ValueError):
        report_config.get_report_config()


def test_report_max_articles_accepts_ten(
    monkeypatch
):

    monkeypatch.setenv(
        "REPORT_MAX_ARTICLES", "10"
    )

    assert report_config.MAX_REPORT_ARTICLES == 10

    assert (
        report_config.get_report_config()["limit"]
        == 10
    )


@pytest.mark.parametrize(
    "value, expected",
    [
        ("true", True),
        ("1", True),
        ("yes", True),
        ("false", False),
        ("0", False),
        ("no", False),
    ],
)
def test_boolean_configuration(
    monkeypatch, value, expected
):

    monkeypatch.setenv(
        "REPORT_EXCLUDE_SENT", value
    )

    monkeypatch.setenv(
        "REPORT_SCHEDULE_ENABLED", value
    )

    config = report_config.get_report_config()

    assert config["exclude_sent"] is expected
    assert config["schedule_enabled"] is expected


@pytest.mark.parametrize(
    "day",
    [
        "mon",
        "tue",
        "wed",
        "thu",
        "fri",
        "sat",
        "sun",
    ],
)
def test_valid_schedule_days(
    monkeypatch, day
):

    monkeypatch.setenv(
        "REPORT_SCHEDULE_DAY_OF_WEEK", day
    )

    assert (
        report_config.get_report_config()[
            "schedule_day_of_week"
        ] == day
    )


def test_schedule_day_normalization(monkeypatch):

    monkeypatch.setenv(
        "REPORT_SCHEDULE_DAY_OF_WEEK", " FRI "
    )

    assert (
        report_config.get_report_config()[
            "schedule_day_of_week"
        ] == "fri"
    )


@pytest.mark.parametrize(
    "hour, minute",
    [
        (0, 0),
        (23, 59),
    ],
)
def test_valid_schedule_boundaries(
    monkeypatch, hour, minute
):

    monkeypatch.setenv(
        "REPORT_SCHEDULE_HOUR", str(hour)
    )

    monkeypatch.setenv(
        "REPORT_SCHEDULE_MINUTE", str(minute)
    )

    config = report_config.get_report_config()

    assert config["schedule_hour"] == hour
    assert config["schedule_minute"] == minute


def test_environment_loading(monkeypatch):

    loader = Mock(return_value=False)

    monkeypatch.setattr(
        report_config,
        "load_dotenv",
        loader,
    )

    report_config.get_report_config()

    loader.assert_called_once_with(
        dotenv_path=report_config.ENV_FILE,
        override=False,
    )


def test_environment_loading_disabled(monkeypatch):

    loader = Mock(return_value=False)

    monkeypatch.setattr(
        report_config,
        "load_dotenv",
        loader,
    )

    report_config.get_report_config(
        load_environment=False
    )

    loader.assert_not_called()


def test_legacy_configuration_helpers(monkeypatch):

    monkeypatch.setenv(
        "REPORT_TEST_INTEGER", "5"
    )

    monkeypatch.setenv(
        "REPORT_TEST_BOOLEAN", "yes"
    )

    assert report_config.read_int(
        "REPORT_TEST_INTEGER",
        3,
        1,
        10,
    ) == 5

    assert report_config.read_bool(
        "REPORT_TEST_BOOLEAN",
        False,
    ) is True
