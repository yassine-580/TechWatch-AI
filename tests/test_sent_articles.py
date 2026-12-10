import pytest

from backend.database import sent_articles


@pytest.fixture
def article_database(isolated_database):
    isolated_database.initialize_database()
    isolated_database.save_articles(
        [
            {"title": "Synthetic one", "link": "https://example.invalid/1"},
            {"title": "Synthetic two", "link": "https://example.invalid/2"},
        ]
    )
    return isolated_database


def test_sent_history_is_persisted_and_idempotent(article_database):
    assert sent_articles.get_sent_article_ids() == set()
    assert sent_articles.mark_articles_as_sent([1, 2, 2]) == 2
    assert sent_articles.get_sent_article_ids() == {1, 2}
    assert sent_articles.mark_articles_as_sent([1, 2]) == 0
    assert sent_articles.get_sent_article_ids() == {1, 2}


def test_sent_history_rejects_unknown_or_invalid_ids(article_database):
    with pytest.raises(ValueError):
        sent_articles.mark_articles_as_sent([1, 999])
    with pytest.raises(ValueError):
        sent_articles.mark_articles_as_sent([True])
    assert sent_articles.get_sent_article_ids() == set()
