from datetime import datetime, timezone

from backend.database.catalog import get_catalog


def prepare_report_data(min_score=60, limit=10):

    if not isinstance(min_score, int) or not 0 <= min_score <= 100:

        raise ValueError(
            "Le score minimal doit etre entre 0 et 100."
        )

    if not isinstance(limit, int) or not 1 <= limit <= 100:

        raise ValueError(
            "La limite doit etre entre 1 et 100."
        )

    catalog = get_catalog()

    selected = []

    for article in catalog["articles"]:

        if not article["analyzed"]:
            continue

        if article["score"] is None:
            continue

        if article["score"] < min_score:
            continue

        selected.append({
            "id": article["id"],
            "title": article["title"],
            "source": article["source"],
            "published": article["published"],
            "url": article["url"],
            "summary": article["summary"],
            "category": article["category"],
            "keywords": article["keywords"],
            "score": article["score"],
            "indexed": article["indexed"]
        })

    selected.sort(
        key=lambda article: (
            -article["score"],
            -article["id"]
        )
    )

    selected = selected[:limit]

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_collected": catalog["total_articles"],
        "total_analyzed": catalog["analyzed_articles"],
        "min_score": min_score,
        "limit": limit,
        "selected_count": len(selected),
        "articles": selected
    }
