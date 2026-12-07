from types import SimpleNamespace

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

    def fake_parse(url):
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

    def fake_parse(url):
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
        lambda _url: _feed(None, [], status=503),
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
        lambda url: parsed_urls.append(url) or _feed("Source", []),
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

    def fake_parse(url):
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
        lambda _url: _feed(None, [{"link": "https://articles.invalid/story"}]),
    )

    articles = rss_collector.collect_rss_articles(["not a valid URL"])

    assert articles[0]["source"] == "Source RSS inconnue"
