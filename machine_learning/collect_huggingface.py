from pathlib import Path
import pandas as pd

from backend.collection.rss_collector import (
    collect_rss_articles,
)

from machine_learning.collect_rss_dataset import (
    clean_text,
    canonical_url,
    fingerprint,
)

RAW = Path("machine_learning/datasets/raw")

OUTPUT = RAW / "huggingface_titles.csv"

FEED_URL = "https://huggingface.co/blog/feed.xml"

LIMIT = 150
SEED = 42


def main():

    if OUTPUT.exists():
        raise FileExistsError(
            "Hugging Face dataset already exists."
        )

    original = pd.read_csv(
        RAW / "techwatch_ml_raw.csv",
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    specialized = pd.read_csv(
        RAW / "rss_specialized.csv",
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    existing = pd.concat(
        [original, specialized],
        ignore_index=True,
    )

    seen_urls = {
        canonical_url(url)
        for url in existing["url"]
    }

    seen_titles = {
        fingerprint(clean_text(title))
        for title in existing["title"]
    }

    articles = collect_rss_articles([FEED_URL])

    print("Retrieved articles:", len(articles))

    records = []

    for article in articles:

        title = clean_text(
            article.get("title")
        )

        url = canonical_url(
            article.get("link")
        )

        if len(title) < 20 or not url:
            continue

        title_hash = fingerprint(title)

        if url in seen_urls:
            continue

        if title_hash in seen_titles:
            continue

        records.append({
            "id": "rss-" + fingerprint(url)[:24],
            "title": title,
            "content": "",
            "source": "Hugging Face",
            "url": url,
            "published_at": article.get("published") or "",
            "source_hint": "Intelligence artificielle",
            "feed_name": "Hugging Face",
            "feed_url": FEED_URL,
            "language": "",
            "category": "",
            "label_origin": "unreviewed",
            "review_status": "pending",
            "reviewer": "",
            "text_format": "title_only",
        })

        seen_urls.add(url)
        seen_titles.add(title_hash)

    df = pd.DataFrame(records)

    if df.empty:
        raise RuntimeError("No eligible articles.")

    print("Eligible unique titles:", len(df))

    df = df.sample(
        n=min(LIMIT, len(df)),
        random_state=SEED,
    ).reset_index(drop=True)

    assert df["id"].is_unique
    assert df["url"].is_unique
    assert df["title"].str.strip().ne("").all()
    assert df["category"].eq("").all()

    df.to_csv(
        OUTPUT,
        index=False,
        encoding="utf-8-sig",
    )

    print("\nSelected titles:", len(df))

    print("\nText format:")
    print(df["text_format"].value_counts())

    print("\nReview status:")
    print(df["review_status"].value_counts())

    print("\nSaved to:", OUTPUT)

    print("No Gemini API calls.")
    print("No SQLite modifications.")
    print("HUGGING FACE COLLECTION COMPLETED")


if __name__ == "__main__":
    main()
