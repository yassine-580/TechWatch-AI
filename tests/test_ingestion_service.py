from types import SimpleNamespace

from fastapi import FastAPI
from fastapi.testclient import TestClient

from backend.api import routes
from backend.collection import ingestion_service
from backend.collection import rss_collector
from backend.database.catalog import get_catalog
from backend.reports import pdf_generator


def test_collect_and_store_articles_counts_new_articles(isolated_database, monkeypatch):
    articles = [
        {
            "title": "Article One",
            "link": "https://articles.invalid/one",
            "source": "Test source",
            "published": None,
            "content": "Body one",
        },
        {
            "title": "Article Two",
            "link": "https://articles.invalid/two",
            "source": "Test source",
            "published": None,
            "content": "Body two",
        },
    ]
    feed_urls = ["https://feeds.invalid/rss"]
    collect = lambda urls: articles if urls == feed_urls else []
    monkeypatch.setattr(ingestion_service, "collect_rss_articles", collect)

    first_result = ingestion_service.collect_and_store_articles(feed_urls)
    second_result = ingestion_service.collect_and_store_articles(feed_urls)

    assert first_result == {"collected_count": 2, "stored_count": 2}
    assert second_result == {"collected_count": 2, "stored_count": 0}
    assert len(isolated_database.get_articles()) == 2


def test_safe_source_flows_through_database_api_and_pdf(
    isolated_database, monkeypatch, tmp_path
):
    feed_url = (
        "https://user:USER_PASSWORD_SENTINEL@feeds.invalid/rss"
        "?token=TOKEN_SENTINEL&api_key=API_KEY_SENTINEL"
        "&password=QUERY_PASSWORD_SENTINEL#FRAGMENT_SENTINEL"
    )
    article_links = [
        "https://articles.invalid/story/one?campaign=keep-this",
        "https://articles.invalid/story/two",
    ]
    entries = [
        {
            "title": "Safe source article one",
            "link": article_links[0],
            "summary": "Simulated content one",
        },
        {
            "title": "Safe source article two",
            "link": article_links[1],
            "summary": "Simulated content two",
        },
        {
            "title": "Duplicate article",
            "link": article_links[0],
            "summary": "Duplicate content",
        },
    ]
    parsed_urls = []

    def fake_parse(url, **_kwargs):
        parsed_urls.append(url)
        return SimpleNamespace(
            status=200,
            bozo=False,
            feed={},
            entries=entries,
        )

    monkeypatch.setattr(rss_collector.feedparser, "parse", fake_parse)
    monkeypatch.setattr(
        routes,
        "get_scheduler_config",
        lambda: SimpleNamespace(feed_urls=(feed_url,)),
    )
    app = FastAPI()
    app.include_router(routes.router)

    with TestClient(app) as client:
        ingest_response = client.post(
            "/api/ingest",
            json={"feed_urls": [feed_url]},
        )
        duplicate_ingest_response = client.post(
            "/api/ingest",
            json={"feed_urls": [feed_url]},
        )
        articles_response = client.get("/api/articles")

    assert ingest_response.status_code == 200
    assert ingest_response.json() == {"collected_count": 2, "stored_count": 2}
    assert duplicate_ingest_response.status_code == 200
    assert duplicate_ingest_response.json() == {
        "collected_count": 2,
        "stored_count": 0,
    }
    assert len(parsed_urls) == 2
    assert articles_response.status_code == 200
    api_articles = articles_response.json()
    assert len(api_articles) == 2
    assert {article["link"] for article in api_articles} == set(article_links)
    assert all(article["source"] == "feeds.invalid" for article in api_articles)

    stored_articles = isolated_database.get_articles()
    assert len(stored_articles) == 2
    assert all(article.source == "feeds.invalid" for article in stored_articles)

    report_path = pdf_generator.generate_pdf_report(
        get_catalog()["articles"], tmp_path / "reports"
    )
    report_content = report_path.read_bytes()
    assert b"feeds.invalid" in report_content
    for article_link in article_links:
        assert article_link.encode() in report_content
    for article_title in (
        "Safe source article one",
        "Safe source article two",
    ):
        assert article_title.encode() in report_content
    for sensitive_value in (
        "USER_PASSWORD_SENTINEL",
        "TOKEN_SENTINEL",
        "API_KEY_SENTINEL",
        "QUERY_PASSWORD_SENTINEL",
        "FRAGMENT_SENTINEL",
    ):
        assert sensitive_value not in articles_response.text
        assert sensitive_value.encode() not in report_content
