import pytest

from backend.integration import report_data


def make_article(article_id, score, analyzed=True):

    return {
        "id": article_id,
        "title": f"Article {article_id}",
        "source": "Test RSS",
        "published": "2026-12-08",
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


def test_invalid_parameters():

    with pytest.raises(ValueError):
        report_data.prepare_report_data(min_score=-1)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(min_score=101)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(limit=0)

    with pytest.raises(ValueError):
        report_data.prepare_report_data(limit=101)
