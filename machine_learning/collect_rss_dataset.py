import hashlib
import time
import logging
from pathlib import Path
from html.parser import HTMLParser
from urllib.parse import (
    urlsplit,
    urlunsplit,
    parse_qsl,
    urlencode,
)

import pandas as pd

from backend.collection.rss_collector import (
    collect_rss_articles,
)

RAW_DIR = Path("machine_learning/datasets/raw")

ORIGINAL = RAW_DIR / "techwatch_ml_raw.csv"
OUTPUT = RAW_DIR / "rss_specialized.csv"

FEEDS = [
    (
        "Hugging Face",
        "https://huggingface.co/blog/feed.xml",
        "Intelligence artificielle",
    ),
    (
        "Google Research",
        "https://research.google/blog/rss/",
        "Intelligence artificielle",
    ),
    (
        "The Hacker News",
        "https://feeds.feedburner.com/TheHackersNews",
        "Cybersecurite",
    ),
    (
        "BleepingComputer",
        "https://www.bleepingcomputer.com/feed/",
        "Cybersecurite",
    ),
    (
        "AWS",
        "https://aws.amazon.com/blogs/aws/feed/",
        "Cloud Computing",
    ),
    (
        "Google Cloud",
        "https://cloud.google.com/blog/rss/",
        "Cloud Computing",
    ),
    (
        "GitHub Blog",
        "https://github.blog/feed/",
        "Developpement logiciel",
    ),
    (
        "Stack Overflow",
        "https://stackoverflow.blog/feed/",
        "Developpement logiciel",
    ),
    (
        "Towards Data Science",
        "https://towardsdatascience.com/feed/",
        "Data Science",
    ),
    (
        "Kubernetes",
        "https://kubernetes.io/feed.xml",
        "DevOps",
    ),
    (
        "Docker",
        "https://www.docker.com/blog/feed/",
        "DevOps",
    ),
    (
        "IoT Now",
        "https://www.iot-now.com/feed/",
        "Reseaux et IoT",
    ),
    (
        "Ars Technica",
        "https://arstechnica.com/feed/",
        "Autre",
    ),
    (
        "Engadget",
        "https://www.engadget.com/rss.xml",
        "Autre",
    ),
]


class TextExtractor(HTMLParser):

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def clean_text(value):

    parser = TextExtractor()
    parser.feed(str(value or ""))
    parser.close()

    return " ".join(
        " ".join(parser.parts).split()
    )


def canonical_url(url):

    try:
        parsed = urlsplit(str(url).strip())

        if parsed.scheme not in ("http", "https"):
            return ""

        if not parsed.hostname:
            return ""

        if parsed.username or parsed.password:
            return ""

        query = [
            (key, value)
            for key, value in parse_qsl(
                parsed.query,
                keep_blank_values=True,
            )
            if not key.lower().startswith("utm_")
            and key.lower() not in (
                "fbclid", "gclid", "mc_cid", "mc_eid"
            )
        ]

        return urlunsplit((
            parsed.scheme.lower(),
            parsed.netloc.lower(),
            parsed.path.rstrip("/") or "/",
            urlencode(sorted(query)),
            "",
        ))

    except ValueError:
        return ""


def fingerprint(text):

    normalized = " ".join(
        text.casefold().split()
    )

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()


def save(records):

    if not records:
        return

    temporary = OUTPUT.with_suffix(".tmp")

    pd.DataFrame(records).to_csv(
        temporary,
        index=False,
        encoding="utf-8-sig",
    )

    temporary.replace(OUTPUT)


def main():

    logging.basicConfig(level=logging.WARNING)

    original = pd.read_csv(
        ORIGINAL,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    records = []

    seen_urls = {
        canonical_url(url)
        for url in original["url"]
    }

    seen_titles = {
        fingerprint(clean_text(title))
        for title in original["title"]
    }

    if OUTPUT.exists():

        previous = pd.read_csv(
            OUTPUT,
            encoding="utf-8-sig",
            keep_default_na=False,
            dtype=str,
        )

        records = previous.to_dict("records")

        seen_urls.update(
            canonical_url(row["url"])
            for row in records
        )

        seen_titles.update(
            fingerprint(row["title"])
            for row in records
        )

    initial_count = len(records)

    print("=" * 65)
    print("TECHWATCH AI - SPECIALIZED RSS DATASET")
    print("=" * 65)

    for name, feed_url, hint in FEEDS:

        print("\nSOURCE:", name)
        print("DOMAIN HINT:", hint)

        try:

            articles = collect_rss_articles(
                [feed_url]
            )

            added = 0

            for article in articles:

                title = clean_text(
                    article.get("title")
                )

                content = clean_text(
                    article.get("content")
                )[:4000]

                url = canonical_url(
                    article.get("link")
                )

                if not title or not url:
                    continue

                if len(content) < 40:
                    continue

                title_hash = fingerprint(title)

                if url in seen_urls:
                    continue

                if title_hash in seen_titles:
                    continue

                records.append({
                    "id": "rss-" + fingerprint(url)[:24],
                    "title": title,
                    "content": content,
                    "source": article.get("source") or name,
                    "url": url,
                    "published_at": article.get("published") or "",
                    "source_hint": hint,
                    "feed_name": name,
                    "feed_url": feed_url,
                    "language": "",
                    "category": "",
                    "label_origin": "unreviewed",
                    "review_status": "pending",
                    "reviewer": "",
                })

                seen_urls.add(url)
                seen_titles.add(title_hash)

                added += 1

            save(records)

            print("Retrieved:", len(articles))
            print("New unique articles:", added)

        except Exception as error:

            print(
                "Collection error:",
                type(error).__name__,
                str(error),
            )

        finally:
            time.sleep(3)

    if not records:
        raise RuntimeError(
            "No specialized RSS articles collected."
        )

    df = pd.DataFrame(records)

    assert df["id"].is_unique
    assert df["url"].is_unique
    assert df["category"].eq("").all()

    print("\n" + "=" * 65)
    print("COLLECTION SUMMARY")
    print("=" * 65)

    print("New articles:", len(df) - initial_count)
    print("Total specialized articles:", len(df))
    print("Original RSS articles:", len(original))
    print("Combined RSS candidates:", len(df) + len(original))

    print("\nDistribution by source:")
    print(df["feed_name"].value_counts())

    print("\nDistribution by domain hint:")
    print(df["source_hint"].value_counts())

    print("\nReview status:")
    print(df["review_status"].value_counts())

    print("\nSaved to:", OUTPUT)
    print("No SQLite modifications.")
    print("No Gemini API calls.")
    print("SPECIALIZED RSS COLLECTION COMPLETED")


if __name__ == "__main__":
    main()
