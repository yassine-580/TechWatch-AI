import pytest

from backend.integration import report_config


@pytest.fixture(autouse=True)
def isolate_env(monkeypatch):

    monkeypatch.setattr(
        report_config, "load_dotenv", lambda: None
    )

    for key in [
        "REPORT_MIN_SCORE",
        "REPORT_MAX_ARTICLES",
        "REPORT_LOOKBACK_DAYS",
        "REPORT_EXCLUDE_SENT"
    ]:
        monkeypatch.delenv(key, raising=False)


def test_default_config():

    assert report_config.get_report_config() == {
        "min_score": 60,
        "limit": 10,
        "lookback_days": 7,
        "exclude_sent": True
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
        "exclude_sent": False
    }


def test_invalid_integer(monkeypatch):

    monkeypatch.setenv(
        "REPORT_MAX_ARTICLES", "invalid"
    )

    with pytest.raises(ValueError):
        report_config.get_report_config()


def test_invalid_range(monkeypatch):

    monkeypatch.setenv(
        "REPORT_LOOKBACK_DAYS", "0"
    )

    with pytest.raises(ValueError):
        report_config.get_report_config()


def test_invalid_boolean(monkeypatch):

    monkeypatch.setenv(
        "REPORT_EXCLUDE_SENT", "invalid"
    )

    with pytest.raises(ValueError):
        report_config.get_report_config()


@pytest.mark.parametrize("value", ["11", "100"])
def test_report_max_articles_rejects_excess(
    monkeypatch, value
):

    monkeypatch.setenv(
        "REPORT_MAX_ARTICLES", value
    )

    with pytest.raises(ValueError):

        report_config.get_report_config()


def test_report_max_articles_accepts_ten(monkeypatch):

    monkeypatch.setenv(
        "REPORT_MAX_ARTICLES", "10"
    )

    assert report_config.get_report_config()["limit"] == 10
