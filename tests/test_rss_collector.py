from types import SimpleNamespace
from urllib.request import Request

from backend.collection import rss_collector


def _feed(title, entries, status=200, bozo=False, bozo_exception=None):
    return SimpleNamespace(
        status=status,
        bozo=bozo,
        bozo_exception=bozo_exception,
        feed={"title": title} if title else {},
        entries=entries,
    )


def test_collects_multiple_mocked_feeds_and_deduplicates(monkeypatch):
    first_entry = {
        "title": "Article One",
        "link": "https://articles.invalid/one",
        "published": "2026-12-01",
        "summary": "First article content",
    }
    duplicate_entry = {
        "title": "Duplicate",
        "link": "https://articles.invalid/one",
        "summary": "Duplicate content",
    }
    second_entry = {
        "link": "https://articles.invalid/two",
        "content": [{"value": "Second article content"}],
    }
    feed_urls = [
        "https://feeds.invalid/one",
        "https://feeds.invalid/two",
    ]
    parse = iter(
        [
            _feed("First source", [first_entry, {"title": "No link"}]),
            _feed(None, [duplicate_entry, second_entry]),
        ]
    )
    parsed_urls = []

    def fake_parse(url, **_kwargs):
        parsed_urls.append(url)
        return next(parse)

    monkeypatch.setattr(rss_collector.feedparser, "parse", fake_parse)

    articles = rss_collector.collect_rss_articles(feed_urls)

    assert parsed_urls == feed_urls
    assert articles == [
        {
            "title": "Article One",
            "link": "https://articles.invalid/one",
            "source": "First source",
            "published": "2026-12-01",
            "content": "First article content",
        },
        {
            "title": "",
            "link": "https://articles.invalid/two",
            "source": "feeds.invalid",
            "published": None,
            "content": "Second article content",
        },
    ]


def test_one_failed_feed_does_not_stop_later_feeds(monkeypatch, caplog):
    feed_urls = [
        "https://feeds.invalid/error",
        "https://feeds.invalid/unavailable",
        "https://feeds.invalid/valid",
    ]
    valid_entry = {"title": "Recovered", "link": "https://articles.invalid/recovered"}
    results = iter(
        [
            OSError("simulated network error"),
            _feed(None, [], status=503),
            _feed("Available source", [valid_entry]),
        ]
    )
    parsed_urls = []

    def fake_parse(url, **_kwargs):
        parsed_urls.append(url)
        result = next(results)
        if isinstance(result, Exception):
            raise result
        return result

    monkeypatch.setattr(rss_collector.feedparser, "parse", fake_parse)

    articles = rss_collector.collect_rss_articles(feed_urls)

    assert parsed_urls == feed_urls
    assert len(articles) == 1
    assert articles[0]["title"] == "Recovered"
    assert "simulated network error" not in caplog.text


def test_sensitive_feed_url_values_are_redacted_from_logs(monkeypatch, caplog):
    feed_url = (
        "https://user:password-sentinel@feeds.invalid/rss"
        "?token=token-sentinel&topic=technology#fragment-sentinel"
    )
    monkeypatch.setattr(
        rss_collector.feedparser,
        "parse",
        lambda _url, **_kwargs: _feed(None, [], status=503),
    )

    rss_collector.collect_rss_articles([feed_url])

    assert "password-sentinel" not in caplog.text
    assert "token-sentinel" not in caplog.text
    assert "fragment-sentinel" not in caplog.text
    assert "feeds.invalid" in caplog.text


def test_parser_receives_original_url(monkeypatch):
    feed_url = "https://feeds.invalid/rss?token=unchanged"
    parsed_urls = []
    monkeypatch.setattr(
        rss_collector.feedparser,
        "parse",
        lambda url, **_kwargs: parsed_urls.append(url) or _feed("Source", []),
    )

    rss_collector.collect_rss_articles([feed_url])

    assert parsed_urls == [feed_url]


def test_missing_feed_title_uses_safe_hostname_and_preserves_original_url(
    monkeypatch,
):
    feed_url = (
        "https://user:USER_PASSWORD_SENTINEL@feeds.invalid/rss"
        "?token=TOKEN_SENTINEL&api_key=API_KEY_SENTINEL"
        "&password=QUERY_PASSWORD_SENTINEL#FRAGMENT_SENTINEL"
    )
    article_link = "https://articles.invalid/story?campaign=keep-this"
    parsed_urls = []
    entry = {"title": "Article", "link": article_link}

    def fake_parse(url, **_kwargs):
        parsed_urls.append(url)
        return _feed(None, [entry])

    monkeypatch.setattr(rss_collector.feedparser, "parse", fake_parse)

    articles = rss_collector.collect_rss_articles([feed_url])

    assert parsed_urls == [feed_url]
    assert articles[0]["source"] == "feeds.invalid"
    assert articles[0]["link"] == article_link
    for sensitive_value in (
        "USER_PASSWORD_SENTINEL",
        "TOKEN_SENTINEL",
        "API_KEY_SENTINEL",
        "QUERY_PASSWORD_SENTINEL",
        "FRAGMENT_SENTINEL",
    ):
        assert sensitive_value not in str(articles[0])


def test_missing_title_and_unparseable_url_use_generic_source(monkeypatch):
    monkeypatch.setattr(
        rss_collector.feedparser,
        "parse",
        lambda _url, **_kwargs: _feed(
            None,
            [{"link": "https://articles.invalid/story"}],
        ),
    )

    articles = rss_collector.collect_rss_articles(["not a valid URL"])

    assert articles[0]["source"] == "Source RSS inconnue"


def test_whitespace_only_article_links_are_skipped(monkeypatch):
    entries = [
        {"title": "Missing link"},
        {"title": "Empty link", "link": ""},
        {"title": "Whitespace link", "link": " \t\n "},
        {"title": "Valid article", "link": "https://articles.invalid/valid"},
    ]

    def fake_parse(feed_url, **_kwargs):
        assert feed_url == "https://feeds.invalid/rss"
        return _feed("Source", entries)

    monkeypatch.setattr(
        rss_collector.feedparser,
        "parse",
        fake_parse,
    )

    articles = rss_collector.collect_rss_articles(["https://feeds.invalid/rss"])

    assert [article["title"] for article in articles] == ["Valid article"]
    assert articles[0]["link"] == "https://articles.invalid/valid"


def test_updated_date_is_used_when_published_is_missing(monkeypatch):
    entry = {
        "title": "Updated article",
        "link": "https://articles.invalid/updated",
        "updated": "2026-12-09T01:00:00Z",
    }

    def fake_parse(feed_url, **_kwargs):
        assert feed_url == "https://feeds.invalid/rss"
        return _feed("Source", [entry])

    monkeypatch.setattr(
        rss_collector.feedparser,
        "parse",
        fake_parse,
    )

    articles = rss_collector.collect_rss_articles(["https://feeds.invalid/rss"])

    assert articles[0]["published"] == "2026-12-09T01:00:00Z"


def test_redirect_handler_allows_same_origin_and_blocks_other_hosts():
    handler = rss_collector._SameOriginRedirectHandler(
        "https://feeds.invalid/rss"
    )
    request = Request("https://feeds.invalid/rss")

    same_origin_redirect = handler.redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "https://feeds.invalid/redirected",
    )
    private_network_redirect = handler.redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "http://127.0.0.1/admin",
    )

    assert same_origin_redirect.full_url == "https://feeds.invalid/redirected"
    assert private_network_redirect is None


def test_redirect_handler_allows_only_http_to_https_same_host_upgrade():
    handler = rss_collector._SameOriginRedirectHandler("http://feeds.invalid/rss")
    request = Request("http://feeds.invalid/rss")

    upgrade = handler.redirect_request(
        request,
        None,
        301,
        "Moved Permanently",
        {},
        "https://feeds.invalid/rss",
    )
    other_port = handler.redirect_request(
        request,
        None,
        302,
        "Found",
        {},
        "http://feeds.invalid:8080/admin",
    )

    assert upgrade.full_url == "https://feeds.invalid/rss"
    assert other_port is None


def test_collector_supplies_same_origin_redirect_handler(monkeypatch):
    received_handlers = []

    def fake_parse(_url, handlers):
        received_handlers.extend(handlers)
        return _feed("Source", [])

    monkeypatch.setattr(rss_collector.feedparser, "parse", fake_parse)

    rss_collector.collect_rss_articles(["https://feeds.invalid/rss"])

    assert len(received_handlers) == 1
    assert isinstance(
        received_handlers[0],
        rss_collector._SameOriginRedirectHandler,
    )
