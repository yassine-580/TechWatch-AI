from sqlalchemy import inspect


def test_initialize_database_creates_articles_table(isolated_database):
    assert not isolated_database.DATABASE_PATH.exists()

    isolated_database.initialize_database()

    assert "articles" in inspect(isolated_database.engine).get_table_names()


def test_save_and_get_articles_deduplicates_by_link(isolated_database):
    isolated_database.initialize_database()
    articles = [
        {
            "title": "First",
            "link": "https://articles.invalid/one",
            "source": "Test source",
            "published": "2026-12-01",
            "content": "Body one",
        },
        {
            "title": "Duplicate in batch",
            "link": "https://articles.invalid/one",
            "source": "Other source",
            "published": None,
            "content": None,
        },
        {
            "title": "Second",
            "link": "https://articles.invalid/two",
            "source": "Test source",
            "published": None,
            "content": "Body two",
        },
    ]

    assert isolated_database.save_articles(articles) == 2
    assert isolated_database.save_articles(articles) == 0

    stored_articles = isolated_database.get_articles()
    assert [article.link for article in stored_articles] == [
        "https://articles.invalid/one",
        "https://articles.invalid/two",
    ]
    assert stored_articles[0].content == "Body one"
