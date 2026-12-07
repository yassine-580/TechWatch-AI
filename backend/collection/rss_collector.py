"""Collecte d'articles à partir de flux RSS."""

import logging
from typing import Any, Dict, Iterable, List, Optional
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import feedparser


logger = logging.getLogger(__name__)


def _redact_feed_url(feed_url: str) -> str:
    """Masque les identifiants et les valeurs de query string pour les logs."""
    try:
        parsed_url = urlsplit(feed_url)
        hostname = parsed_url.hostname
        port = parsed_url.port
    except ValueError:
        return "<URL masquée>"

    if not parsed_url.scheme or not hostname:
        return "<URL masquée>"

    if ":" in hostname and not hostname.startswith("["):
        hostname = f"[{hostname}]"
    netloc = f"{hostname}:{port}" if port is not None else hostname
    if parsed_url.username is not None or parsed_url.password is not None:
        netloc = f"<identifiants masqués>@{netloc}"

    query = urlencode(
        [
            (key, "[MASQUÉ]")
            for key, _ in parse_qsl(parsed_url.query, keep_blank_values=True)
        ]
    )
    return urlunsplit((parsed_url.scheme, netloc, parsed_url.path, query, ""))


def _get_article_content(entry: Any) -> Optional[str]:
    """Récupère le résumé ou le contenu complet lorsqu'il est disponible."""
    summary = entry.get("summary")
    if summary:
        return str(summary)

    contents = entry.get("content", [])
    for content in contents:
        value = content.get("value")
        if value:
            return str(value)

    return None


def _get_feed_source(feed_info: Any, feed_url: str) -> str:
    """Utilise le titre du flux ou un nom d'hôte sans données sensibles."""
    title = feed_info.get("title")
    if title:
        return str(title)

    try:
        hostname = urlsplit(feed_url).hostname
    except ValueError:
        hostname = None

    return hostname or "Source RSS inconnue"


def collect_rss_articles(
    feed_urls: Iterable[str],
) -> List[Dict[str, Optional[str]]]:
    """Récupère les articles de flux RSS et élimine les liens en double.

    Chaque article contient son titre, son lien, sa source, sa date de
    publication et son contenu. Les erreurs d'un flux sont journalisées sans
    empêcher la collecte des flux suivants.
    """
    articles: List[Dict[str, Optional[str]]] = []
    seen_links = set()

    for feed_url in feed_urls:
        try:
            feed = feedparser.parse(feed_url)
        except (OSError, ValueError) as exc:
            logger.warning(
                "Impossible de récupérer le flux RSS %s (erreur %s)",
                _redact_feed_url(feed_url),
                type(exc).__name__,
            )
            continue

        status = getattr(feed, "status", None)
        if status is not None and status >= 400:
            logger.warning(
                "Flux RSS indisponible (statut HTTP %s) : %s",
                status,
                _redact_feed_url(feed_url),
            )
            continue

        if getattr(feed, "bozo", False):
            bozo_exception = getattr(feed, "bozo_exception", None)
            logger.warning(
                "Le flux RSS %s contient une erreur de lecture (%s)",
                _redact_feed_url(feed_url),
                type(bozo_exception).__name__ if bozo_exception else "format invalide",
            )

        feed_info = getattr(feed, "feed", {})
        source = _get_feed_source(feed_info, feed_url)

        for entry in getattr(feed, "entries", []):
            link = entry.get("link")
            if not link:
                # Le lien sert d'identifiant : un article sans lien ne peut pas
                # être dédupliqué de façon fiable.
                continue

            link = str(link).strip()
            if not link or link in seen_links:
                continue
            seen_links.add(link)

            title = entry.get("title")
            published = entry.get("published") or entry.get("updated")
            articles.append(
                {
                    "title": str(title) if title else "",
                    "link": link,
                    "source": str(source),
                    "published": str(published) if published else None,
                    "content": _get_article_content(entry),
                }
            )

    return articles
