"""Coordination entre la collecte RSS et le stockage SQLite."""

from typing import Dict, Iterable

from backend.collection.rss_collector import collect_rss_articles
from backend.database.database import initialize_database, save_articles


def collect_and_store_articles(feed_urls: Iterable[str]) -> Dict[str, int]:
    """Collecte les articles, les enregistre et retourne les deux compteurs.

    Les exceptions du collecteur ou de la base de données sont propagées afin
    que l'appelant puisse les traiter sans perdre leur contexte.
    """
    articles = collect_rss_articles(feed_urls)
    initialize_database()
    stored_count = save_articles(articles)

    return {
        "collected_count": len(articles),
        "stored_count": stored_count,
    }
