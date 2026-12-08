from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime

from backend.database.catalog import get_catalog
from backend.database.sent_articles import get_sent_article_ids
from backend.integration.report_config import get_report_config


def normalize_published(value):

    if not isinstance(value, str) or not value.strip():
        return None

    value = value.strip()

    try:

        try:
            date = datetime.fromisoformat(
                value.replace("Z", "+00:00")
            )

        except ValueError:
            date = parsedate_to_datetime(value)

        if date.tzinfo is None:
            date = date.replace(tzinfo=timezone.utc)

        return date.astimezone(timezone.utc).isoformat()

    except (ValueError, TypeError, OverflowError):
        return None


def normalize_keywords(value):

    if not isinstance(value, list):
        return []

    return [
        keyword.strip()
        for keyword in value
        if isinstance(keyword, str) and keyword.strip()
    ]


def prepare_report_data(
    min_score=None,
    limit=None,
    *,
    lookback_days=None,
    exclude_sent=None,
    now=None
):

    config = get_report_config()

    if min_score is None:
        min_score = config["min_score"]

    if limit is None:
        limit = config["limit"]

    if lookback_days is None:
        lookback_days = config["lookback_days"]

    if exclude_sent is None:
        exclude_sent = config["exclude_sent"]

    if type(min_score) is not int or not 0 <= min_score <= 100:
        raise ValueError(
            "Le score minimal doit etre entre 0 et 100."
        )

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError(
            "La limite doit etre entre 1 et 100."
        )

    if type(lookback_days) is not int or not 1 <= lookback_days <= 365:
        raise ValueError(
            "La periode doit etre entre 1 et 365 jours."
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

    sent_ids = (
        get_sent_article_ids()
        if exclude_sent
        else set()
    )

    selected = []

    for article in catalog["articles"]:

        if not article["analyzed"]:
            continue

        if article["score"] is None:
            continue

        if article["score"] < min_score:
            continue

        if article["id"] in sent_ids:
            continue

        published = normalize_published(
            article["published"]
        )

        if published is None:
            continue

        published_date = datetime.fromisoformat(
            published
        )

        if not period_start <= published_date <= now:
            continue

        selected.append({
            "id": article["id"],
            "title": article["title"],
            "source": article["source"],
            "published": published,
            "url": article["url"],
            "summary": article["summary"],
            "category": article["category"],
            "keywords": normalize_keywords(
                article["keywords"]
            ),
            "score": article["score"],
            "indexed": article["indexed"] is True
        })

    selected.sort(
        key=lambda article: (
            -article["score"],
            -article["id"]
        )
    )

    selected = selected[:limit]

    return {
        "generated_at": now.isoformat(),
        "period_start": period_start.isoformat(),
        "period_end": now.isoformat(),
        "lookback_days": lookback_days,
        "exclude_sent": exclude_sent,
        "total_collected": catalog["total_articles"],
        "total_analyzed": catalog["analyzed_articles"],
        "min_score": min_score,
        "limit": limit,
        "selected_count": len(selected),
        "articles": selected
    }
