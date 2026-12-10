"""Selection des articles eligibles au bulletin hebdomadaire."""

from collections.abc import Mapping
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

from backend.database.catalog import get_catalog
from backend.database.sent_articles import get_sent_article_ids
from backend.integration.report_config import (
    get_report_config,
    MAX_REPORT_ARTICLES,
)


def normalize_published(value):
    """Normalise une date ISO ou RSS en chaine ISO 8601 UTC."""

    if not isinstance(value, str) or not value.strip():
        return None

    value = value.strip()

    try:
        try:
            published = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        except ValueError:
            published = parsedate_to_datetime(value)

        if published.tzinfo is None:
            published = published.replace(
                tzinfo=timezone.utc
            )

        return published.astimezone(
            timezone.utc
        ).isoformat()

    except (TypeError, ValueError, OverflowError):
        return None


def normalize_keywords(value):
    """Retourne une liste de mots-cles textuels valides."""

    if not isinstance(value, list):
        return []

    return [
        item.strip()
        for item in value
        if isinstance(item, str) and item.strip()
    ]


# Compatibilite avec les deux implementations.
_normalize_keywords = normalize_keywords


def prepare_report_data(
    min_score=None,
    limit=None,
    *,
    lookback_days=None,
    exclude_sent=None,
    now=None,
):
    """Prepare les donnees du bulletin sans appel Gemini."""

    config = get_report_config()

    min_score = (
        config["min_score"]
        if min_score is None
        else min_score
    )

    limit = (
        config["limit"]
        if limit is None
        else limit
    )

    lookback_days = (
        config["lookback_days"]
        if lookback_days is None
        else lookback_days
    )

    exclude_sent = (
        config["exclude_sent"]
        if exclude_sent is None
        else exclude_sent
    )

    if type(min_score) is not int or not 0 <= min_score <= 100:
        raise ValueError(
            "Le score minimal doit etre compris entre 0 et 100."
        )

    if (
        type(limit) is not int
        or not 1 <= limit <= MAX_REPORT_ARTICLES
    ):
        raise ValueError(
            "La limite doit etre comprise entre 1 et 10."
        )

    if (
        type(lookback_days) is not int
        or not 1 <= lookback_days <= 365
    ):
        raise ValueError(
            "La periode doit etre comprise entre 1 et 365 jours."
        )

    if type(exclude_sent) is not bool:
        raise ValueError(
            "exclude_sent doit etre un booleen."
        )

    if now is None:
        now = datetime.now(timezone.utc)

    if (
        not isinstance(now, datetime)
        or now.tzinfo is None
        or now.utcoffset() is None
    ):
        raise ValueError(
            "now doit contenir un fuseau horaire."
        )

    now = now.astimezone(timezone.utc)

    period_start = now - timedelta(
        days=lookback_days
    )

    catalog = get_catalog()

    if (
        not isinstance(catalog, Mapping)
        or not isinstance(catalog.get("articles"), list)
    ):
        raise ValueError(
            "Le catalogue d'articles est invalide."
        )

    sent_ids = (
        get_sent_article_ids()
        if exclude_sent
        else set()
    )

    selected = []

    for article in catalog["articles"]:

        if not isinstance(article, Mapping):
            continue

        if article.get("analyzed") is not True:
            continue

        article_id = article.get("id")
        score = article.get("score")

        if type(article_id) is not int or article_id <= 0:
            continue

        if (
            type(score) is not int
            or not min_score <= score <= 100
        ):
            continue

        if article_id in sent_ids:
            continue

        published = normalize_published(
            article.get("published")
        )

        if published is None:
            continue

        published_date = datetime.fromisoformat(
            published
        )

        if not period_start <= published_date <= now:
            continue

        title = article.get("title")
        source = article.get("source")
        url = article.get("url")
        summary = article.get("summary")
        category = article.get("category")

        summary = (
            summary
            if isinstance(summary, str)
            else ""
        )

        # Ne jamais transmettre automatiquement
        # le contenu RSS brut dans le bulletin.
        report_content = (
            summary
            if summary.strip()
            else (
                "Non disponible "
                "(contenu brut omis pour confidentialite)"
            )
        )

        selected.append({
            "id": article_id,
            "title": (
                title
                if isinstance(title, str)
                else "Sans titre"
            ),
            "source": (
                source
                if isinstance(source, str)
                else "Inconnue"
            ),
            "published": published,
            "url": (
                url
                if isinstance(url, str)
                else ""
            ),
            "summary": summary,
            "content": report_content,
            "category": (
                category
                if isinstance(category, str)
                else ""
            ),
            "keywords": normalize_keywords(
                article.get("keywords")
            ),
            "score": score,
            "indexed": article.get("indexed") is True,
        })

    selected.sort(
        key=lambda article: (
            -article["score"],
            -article["id"],
        )
    )

    selected = selected[:limit]

    return {
        "generated_at": now.isoformat(),
        "period_start": period_start.isoformat(),
        "period_end": now.isoformat(),
        "lookback_days": lookback_days,
        "exclude_sent": exclude_sent,
        "total_collected": catalog.get(
            "total_articles",
            len(catalog["articles"]),
        ),
        "total_analyzed": catalog.get(
            "analyzed_articles",
            0,
        ),
        "min_score": min_score,
        "limit": limit,
        "selected_count": len(selected),
        "articles": selected,
    }
