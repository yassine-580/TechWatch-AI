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


def make_article(article_id, score, analyzed=True):

    return {
        "id": article_id,
        "title": f"Article {article_id}",
        "source": "Test RSS",
        "published": datetime.now(timezone.utc).isoformat(),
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

    result = report_data.prepare_report_data()

    assert result["selected_count"] == 3
    assert result["total_collected"] == 5
    assert result["total_analyzed"] == 4

    assert all(
        article["score"] >= 60
        for article in result["articles"]
    )


def test_report_sorting(sample_catalog):

    result = report_data.prepare_report_data()

    scores = [
        article["score"]
        for article in result["articles"]
    ]

    assert scores == [90, 75, 65]


def test_report_limit(sample_catalog):

    result = report_data.prepare_report_data(
        min_score=0,
        limit=2
    )

    assert result["selected_count"] == 2

    assert [
        article["score"]
        for article in result["articles"]
    ] == [90, 75]


def test_empty_selection(sample_catalog):

    result = report_data.prepare_report_data(
        min_score=100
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

    assert report_data.prepare_report_data()["articles"] == []


def test_invalid_parameters():

    with pytest.raises(ValueError):
        report_data.prepare_report_data(min_score=-1)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(min_score=101)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(limit=0)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(limit=101)
