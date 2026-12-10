"""Sélection des articles éligibles au bulletin hebdomadaire."""

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from backend.database.catalog import get_catalog
from backend.database.sent_articles import get_sent_article_ids
from backend.integration.report_config import get_report_config


def normalize_published(value):
    """Normalise les dates ISO/RSS en UTC; les dates naïves sont considérées UTC."""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        try:
            published = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            published = parsedate_to_datetime(value.strip())
        if published.tzinfo is None:
            published = published.replace(tzinfo=timezone.utc)
        return published.astimezone(timezone.utc)
    except (TypeError, ValueError, OverflowError):
        return None


def _normalize_keywords(value):
    if not isinstance(value, list):
        return []
    return [item.strip() for item in value if isinstance(item, str) and item.strip()]


def prepare_report_data(
    min_score=None,
    limit=None,
    *,
    lookback_days=None,
    exclude_sent=None,
    now=None,
):
    config = get_report_config()
    min_score = config["min_score"] if min_score is None else min_score
    limit = config["limit"] if limit is None else limit
    lookback_days = config["lookback_days"] if lookback_days is None else lookback_days
    exclude_sent = config["exclude_sent"] if exclude_sent is None else exclude_sent

    if type(min_score) is not int or not 0 <= min_score <= 100:
        raise ValueError("Le score minimal doit être compris entre 0 et 100.")
    if type(limit) is not int or not 1 <= limit <= 10:
        raise ValueError("La limite doit être comprise entre 1 et 10.")
    if type(lookback_days) is not int or not 1 <= lookback_days <= 365:
        raise ValueError("La période doit être comprise entre 1 et 365 jours.")
    if type(exclude_sent) is not bool:
        raise ValueError("exclude_sent doit être un booléen.")

    now = datetime.now(timezone.utc) if now is None else now
    if not isinstance(now, datetime) or now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("now doit contenir un fuseau horaire.")
    now = now.astimezone(timezone.utc)
    period_start = now - timedelta(days=lookback_days)

    catalog = get_catalog()
    if not isinstance(catalog, Mapping) or not isinstance(catalog.get("articles"), list):
        raise ValueError("Le catalogue d'articles est invalide.")
    sent_ids = get_sent_article_ids() if exclude_sent else set()
    selected = []

    for article in catalog["articles"]:
        if not isinstance(article, Mapping) or article.get("analyzed") is not True:
            continue
        article_id = article.get("id")
        score = article.get("score")
        if type(article_id) is not int or article_id <= 0:
            continue
        if type(score) is not int or not min_score <= score <= 100:
            continue
        if article_id in sent_ids:
            continue
        published = normalize_published(article.get("published"))
        if published is None or not period_start <= published <= now:
            continue

        selected.append(
            {
                "id": article_id,
                "title": article.get("title") if isinstance(article.get("title"), str) else "Sans titre",
                "source": article.get("source") if isinstance(article.get("source"), str) else "Inconnue",
                "published": published.isoformat(),
                "url": article.get("url") if isinstance(article.get("url"), str) else "",
                "summary": article.get("summary") if isinstance(article.get("summary"), str) else "",
                "content": article.get("summary")
                if isinstance(article.get("summary"), str) and article.get("summary").strip()
                else "Non disponible (contenu brut omis pour confidentialité)",
                "category": article.get("category") if isinstance(article.get("category"), str) else "",
                "keywords": _normalize_keywords(article.get("keywords")),
                "score": score,
                "indexed": article.get("indexed") is True,
            }
        )

    selected.sort(key=lambda article: (-article["score"], -article["id"]))
    selected = selected[:limit]
    return {
        "generated_at": now.isoformat(),
        "period_start": period_start.isoformat(),
        "period_end": now.isoformat(),
        "lookback_days": lookback_days,
        "exclude_sent": exclude_sent,
        "total_collected": catalog.get("total_articles", len(catalog["articles"])),
        "total_analyzed": catalog.get("analyzed_articles", 0),
        "min_score": min_score,
        "limit": limit,
        "selected_count": len(selected),
        "articles": selected,
    }
