from datetime import datetime, timezone

import pytest

from backend.integration import report_data
from datetime import datetime, timezone


@pytest.fixture(autouse=True)
def isolated_reporting_configuration(monkeypatch):
    monkeypatch.setattr(
        report_data,
        "get_report_config",
        lambda: {
            "min_score": 60,
            "limit": 10,
            "lookback_days": 7,
            "exclude_sent": True,
        },
    )
    monkeypatch.setattr(report_data, "get_sent_article_ids", lambda: set())




@pytest.fixture(autouse=True)
def isolate_reporting(monkeypatch):

    monkeypatch.setattr(
        report_data,
        "get_sent_article_ids",
        lambda: set()
    )

    monkeypatch.setattr(
        report_data,
        "get_report_config",
        lambda: {
            "min_score": 60,
            "limit": 10,
            "lookback_days": 7,
            "exclude_sent": True
        }
    )


REFERENCE_NOW = datetime(
    2026, 12, 8, 12, 0,
    tzinfo=timezone.utc
)

def make_article(article_id, score, analyzed=True):

    return {
        "id": article_id,
        "title": f"Article {article_id}",
        "source": "Test RSS",
        "published": "2026-12-08T00:00:00+00:00",
        "url": f"https://example.com/{article_id}",
        "summary": "Resume de test" if analyzed else None,
        "category": "Cybersecurite" if analyzed else None,
        "keywords": ["Cybersecurite"] if analyzed else [],
        "score": score,
        "analyzed": analyzed,
        "indexed": analyzed
    }


@pytest.fixture
def sample_catalog(monkeypatch):

    articles = [
        make_article(1, 65),
        make_article(2, 90),
        make_article(3, 40),
        make_article(4, None, False),
        make_article(5, 75)
    ]

    monkeypatch.setattr(
        report_data,
        "get_catalog",
        lambda: {
            "total_articles": 5,
            "analyzed_articles": 4,
            "articles": articles
        }
    )


def test_report_selection(sample_catalog):

    result = report_data.prepare_report_data(now=REFERENCE_NOW)

    assert result["selected_count"] == 3
    assert result["total_collected"] == 5
    assert result["total_analyzed"] == 4

    assert all(
        article["score"] >= 60
        for article in result["articles"]
    )


def test_report_sorting(sample_catalog):

    result = report_data.prepare_report_data(now=REFERENCE_NOW)

    scores = [
        article["score"]
        for article in result["articles"]
    ]

    assert scores == [90, 75, 65]


def test_report_limit(sample_catalog):

    result = report_data.prepare_report_data(
        min_score=0,
        limit=2,
        now=REFERENCE_NOW
    )

    assert result["selected_count"] == 2

    assert [
        article["score"]
        for article in result["articles"]
    ] == [90, 75]


def test_empty_selection(sample_catalog):

    result = report_data.prepare_report_data(
        min_score=100,
        now=REFERENCE_NOW
    )

    assert result["selected_count"] == 0
    assert result["articles"] == []


def test_report_rejects_values_above_absolute_limit():
    for limit in (11, 100):
        with pytest.raises(ValueError):
            report_data.prepare_report_data(limit=limit)


def test_report_filters_weekly_window_and_normalizes_utc(monkeypatch):
    now = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)
    articles = [make_article(1, 90), make_article(2, 80), make_article(3, 70)]
    articles[0]["published"] = "2026-12-08T15:00:00+03:00"
    articles[1]["published"] = "2026-12-02T12:00:00Z"
    articles[2]["published"] = "2026-12-11T00:00:00Z"
    monkeypatch.setattr(
        report_data,
        "get_catalog",
        lambda: {
            "total_articles": 3,
            "analyzed_articles": 3,
            "articles": articles,
        },
    )

    result = report_data.prepare_report_data(now=now)

    assert [article["id"] for article in result["articles"]] == [1]
    assert result["articles"][0]["published"] == "2026-12-08T12:00:00+00:00"


def test_report_excludes_sent_articles(monkeypatch):
    monkeypatch.setattr(
        report_data,
        "get_catalog",
        lambda: {
            "total_articles": 1,
            "analyzed_articles": 1,
            "articles": [make_article(1, 90)],
        },
    )
    monkeypatch.setattr(report_data, "get_sent_article_ids", lambda: {1})

    assert report_data.prepare_report_data(now=REFERENCE_NOW)["articles"] == []


def test_invalid_parameters():

    with pytest.raises(ValueError):
        report_data.prepare_report_data(min_score=-1)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(min_score=101)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(limit=0)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(limit=101)


def test_normalize_rss_date():

    result = report_data.normalize_published(
        "Mon, 07 Dec 2026 14:18:44 +0000"
    )

    assert result == "2026-12-07T14:18:44+00:00"


def test_normalize_iso_date():

    result = report_data.normalize_published(
        "2026-12-07T14:18:44Z"
    )

    assert result == "2026-12-07T14:18:44+00:00"


def test_normalize_timezone():

    result = report_data.normalize_published(
        "2026-12-07T15:18:44+01:00"
    )

    assert result == "2026-12-07T14:18:44+00:00"


def test_normalize_naive_date():

    result = report_data.normalize_published(
        "2026-12-07T14:18:44"
    )

    assert result == "2026-12-07T14:18:44+00:00"


def test_missing_publication_date():

    for value in [None, "", " ", 123]:

        assert report_data.normalize_published(
            value
        ) is None


def test_invalid_publication_date():

    assert report_data.normalize_published(
        "invalid-date"
    ) is None


def test_normalize_keywords():

    result = report_data.normalize_keywords(
        [" IA ", "Cloud", None, 123, ""]
    )

    assert result == ["IA", "Cloud"]


def test_missing_keywords():

    for value in [None, "", 123, {}]:

        assert report_data.normalize_keywords(
            value
        ) == []


def test_report_stable_types(monkeypatch):

    article = make_article(1, 80)

    article["published"] = "2026-12-08"
    article["keywords"] = None
    article["indexed"] = None

    monkeypatch.setattr(
        report_data,
        "get_catalog",
        lambda: {
            "total_articles": 1,
            "analyzed_articles": 1,
            "articles": [article]
        }
    )

    result = report_data.prepare_report_data(now=REFERENCE_NOW)

    selected = result["articles"][0]

    assert selected["published"] == "2026-12-08T00:00:00+00:00"
    assert selected["keywords"] == []
    assert selected["indexed"] is False

    assert isinstance(selected["keywords"], list)
    assert isinstance(selected["indexed"], bool)


def test_report_rejects_boolean_parameters():

    with pytest.raises(ValueError):
        report_data.prepare_report_data(min_score=True)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(limit=True)


@pytest.fixture
def weekly_catalog(monkeypatch):

    articles = [
        make_article(1, 95),
        make_article(2, 90),
        make_article(3, 85),
        make_article(4, 80),
        make_article(5, 75),
        make_article(6, 70),
        make_article(7, 65)
    ]

    articles[0]["published"] = "2026-11-29"
    articles[1]["published"] = "2026-12-07"
    articles[2]["published"] = "2026-12-05"
    articles[3]["published"] = "2026-12-09"
    articles[4]["published"] = "invalid"
    articles[5]["published"] = None
    articles[6]["published"] = "2026-12-01T12:00:00Z"

    monkeypatch.setattr(
        report_data,
        "get_catalog",
        lambda: {
            "total_articles": 7,
            "analyzed_articles": 7,
            "articles": articles
        }
    )


def test_weekly_period(weekly_catalog):

    result = report_data.prepare_report_data(
        now=REFERENCE_NOW
    )

    assert [
        article["id"]
        for article in result["articles"]
    ] == [2, 3, 7]


def test_exclude_sent_articles(
    weekly_catalog, monkeypatch
):

    monkeypatch.setattr(
        report_data,
        "get_sent_article_ids",
        lambda: {2, 7}
    )

    result = report_data.prepare_report_data(
        now=REFERENCE_NOW
    )

    assert [
        article["id"]
        for article in result["articles"]
    ] == [3]


def test_include_sent_articles(
    weekly_catalog, monkeypatch
):

    monkeypatch.setattr(
        report_data,
        "get_sent_article_ids",
        lambda: {2}
    )

    result = report_data.prepare_report_data(
        exclude_sent=False,
        now=REFERENCE_NOW
    )

    assert result["selected_count"] == 3


def test_custom_lookback(weekly_catalog):

    result = report_data.prepare_report_data(
        lookback_days=2,
        now=REFERENCE_NOW
    )

    assert [
        article["id"]
        for article in result["articles"]
    ] == [2]


def test_report_period_metadata(weekly_catalog):

    result = report_data.prepare_report_data(
        now=REFERENCE_NOW
    )

    assert result["lookback_days"] == 7

    assert result["period_start"] == (
        "2026-12-01T12:00:00+00:00"
    )

    assert result["period_end"] == (
        "2026-12-08T12:00:00+00:00"
    )


def test_invalid_weekly_parameters():

    for value in [0, -1, 366, True]:

        with pytest.raises(ValueError):

            report_data.prepare_report_data(
                lookback_days=value
            )

    with pytest.raises(ValueError):

        report_data.prepare_report_data(
            exclude_sent="true"
        )

    with pytest.raises(ValueError):

        report_data.prepare_report_data(
            now=datetime(2026, 12, 8)
        )


@pytest.mark.parametrize("value", [11, 100])
def test_report_rejects_excessive_limit(value):

    with pytest.raises(ValueError):

        report_data.prepare_report_data(
            limit=value
        )


def test_report_accepts_maximum_limit(monkeypatch):

    articles = [
        make_article(article_id, 80)
        for article_id in range(1, 16)
    ]

    monkeypatch.setattr(
        report_data,
        "get_catalog",
        lambda: {
            "total_articles": 15,
            "analyzed_articles": 15,
            "articles": articles
        }
    )

    result = report_data.prepare_report_data(
        limit=10,
        now=REFERENCE_NOW
    )

    assert result["limit"] == 10
    assert result["selected_count"] == 10
    assert len(result["articles"]) == 10
