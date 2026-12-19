import time
import re
import requests
import pandas as pd
import xml.etree.ElementTree as ET
from pathlib import Path

API_URL = "https://export.arxiv.org/api/query"

RAW_DIR = Path("machine_learning/datasets/raw")

INPUT = RAW_DIR / "arxiv_articles.csv"
OUTPUT = RAW_DIR / "arxiv_enriched.csv"

TARGET = 100
PAGE_SIZE = 100
MAX_PAGES = 5

QUERIES = {
    "Intelligence artificielle": (
        "cat:cs.AI", "cs.AI"
    ),
    "Cybersecurite": (
        "cat:cs.CR", "cs.CR"
    ),
    "Cloud Computing": (
        "cat:cs.DC", "cs.DC"
    ),
    "Developpement logiciel": (
        "cat:cs.SE", "cs.SE"
    ),
    "Data Science": (
        "cat:stat.AP", "stat.AP"
    ),
    "Reseaux et IoT": (
        "cat:cs.NI", "cs.NI"
    ),
    "DevOps": (
        'ti:DevOps OR ti:"continuous integration" '
        'OR ti:"continuous delivery" '
        'OR ti:"continuous deployment"',
        None
    ),
    "Autre": (
        "cat:cs.HC OR cat:cs.CY OR cat:cs.GR",
        None
    ),
}

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}

def clean(text):
    return " ".join((text or "").split())

def paper_key(url):
    return re.sub(r"v\d+$", "", url).split("/abs/")[-1]

def save(records):
    df = pd.DataFrame(records)

    temporary = OUTPUT.with_suffix(".tmp")

    df.to_csv(
        temporary,
        index=False,
        encoding="utf-8-sig"
    )

    temporary.replace(OUTPUT)

    return df

def main():

    if OUTPUT.exists():
        df = pd.read_csv(
            OUTPUT,
            keep_default_na=False
        )
    else:
        df = pd.read_csv(
            INPUT,
            keep_default_na=False
        )

    records = df.to_dict("records")

    seen_ids = {
        paper_key(str(r["url"]))
        for r in records
    }

    seen_titles = {
        clean(r["title"]).casefold()
        for r in records
    }

    session = requests.Session()

    session.headers.update({
        "User-Agent": "TechWatchAI-AcademicProject/1.0"
    })

    for category, (query, primary_code) in QUERIES.items():

        count = sum(
            r["category"] == category
            for r in records
        )

        print("\nCATEGORY:", category)
        print("Existing:", count)

        for page in range(MAX_PAGES):

            if count >= TARGET:
                break

            try:
                response = session.get(
                    API_URL,
                    params={
                        "search_query": query,
                        "start": page * PAGE_SIZE,
                        "max_results": PAGE_SIZE,
                        "sortBy": "submittedDate",
                        "sortOrder": "descending",
                    },
                    timeout=90,
                )

                response.raise_for_status()

                root = ET.fromstring(
                    response.content
                )

                entries = root.findall(
                    "atom:entry", NS
                )

                if not entries:
                    break

                added = 0

                for entry in entries:

                    primary = entry.find(
                        "arxiv:primary_category", NS
                    )

                    code = (
                        primary.attrib.get("term", "")
                        if primary is not None
                        else ""
                    )

                    if primary_code and code != primary_code:
                        continue

                    title = clean(
                        entry.findtext("atom:title", "", NS)
                    )

                    content = clean(
                        entry.findtext("atom:summary", "", NS)
                    )

                    url = entry.findtext(
                        "atom:id", "", NS
                    ).strip()

                    if not title or not content or not url:
                        continue

                    pid = paper_key(url)
                    title_key = title.casefold()

                    if pid in seen_ids:
                        continue

                    if title_key in seen_titles:
                        continue

                    records.append({
                        "id": f"arxiv-{pid}",
                        "title": title,
                        "content": content,
                        "source": "arXiv",
                        "url": f"https://arxiv.org/abs/{pid}",
                        "published_at": entry.findtext(
                            "atom:published", "", NS
                        ),
                        "gemini_category": "",
                        "category": category,
                        "language": "en",
                        "label_origin": "source_weak_label",
                        "source_category": code,
                    })

                    seen_ids.add(pid)
                    seen_titles.add(title_key)

                    count += 1
                    added += 1

                    if count >= TARGET:
                        break

                save(records)

                print(
                    f"Page {page + 1}: "
                    f"+{added}, total={count}"
                )

            except (
                requests.RequestException,
                ET.ParseError,
            ) as error:

                print("Collection error:", error)
                break

            finally:
                time.sleep(4)

        print("Final count:", count)

    result = save(records)

    print("\nTOTAL PUBLICATIONS:", len(result))

    print("\nCATEGORY DISTRIBUTION:")
    print(result["category"].value_counts())

    print("\nSaved to:", OUTPUT)

    print("Thank you to arXiv for use of its open access interoperability.")
    print("DATASET ENRICHMENT COMPLETED")

if __name__ == "__main__":
    main()
