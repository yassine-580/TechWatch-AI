import time
import re
import requests
import pandas as pd
import xml.etree.ElementTree as ET

from pathlib import Path

API_URL = "https://export.arxiv.org/api/query"

OUTPUT_PATH = Path(
    "machine_learning/datasets/raw/arxiv_articles.csv"
)

CATEGORY_MAPPING = {
    "cs.AI": "Intelligence artificielle",
    "cs.CR": "Cybersecurite",
    "cs.DC": "Cloud Computing",
    "cs.SE": "Developpement logiciel",
    "stat.AP": "Data Science",
    "cs.NI": "Reseaux et IoT",
}

NS = {
    "atom": "http://www.w3.org/2005/Atom",
    "arxiv": "http://arxiv.org/schemas/atom",
}

LIMIT = 100

def clean_text(text):
    return " ".join((text or "").split())

def collect():
    records = []

    for code, category in CATEGORY_MAPPING.items():

        print("\nCollecting:", category)

        params = {
            "search_query": f"cat:{code}",
            "start": 0,
            "max_results": LIMIT,
            "sortBy": "submittedDate",
            "sortOrder": "descending",
        }

        try:
            response = requests.get(
                API_URL,
                params=params,
                timeout=90,
                headers={
                    "User-Agent": "TechWatchAI-AcademicProject/1.0"
                },
            )

            response.raise_for_status()

            root = ET.fromstring(response.content)

            count = 0

            for entry in root.findall("atom:entry", NS):

                primary = entry.find(
                    "arxiv:primary_category", NS
                )

                if primary is None:
                    continue

                if primary.attrib.get("term") != code:
                    continue

                title = clean_text(
                    entry.findtext("atom:title", "", NS)
                )

                content = clean_text(
                    entry.findtext("atom:summary", "", NS)
                )

                url = entry.findtext(
                    "atom:id", "", NS
                ).strip()

                published = entry.findtext(
                    "atom:published", "", NS
                )

                if not title or not content or not url:
                    continue

                url = re.sub(r"v\d+$", "", url)
                paper_id = url.split("/abs/")[-1]

                records.append({
                    "id": f"arxiv-{paper_id}",
                    "title": title,
                    "content": content,
                    "source": "arXiv",
                    "url": url,
                    "published_at": published,
                    "gemini_category": "",
                    "category": category,
                    "language": "en",
                    "label_origin": "source_weak_label",
                    "source_category": code,
                })

                count += 1

            print("Collected:", count)

        except (
            requests.RequestException,
            ET.ParseError,
        ) as error:

            print("Collection error:", error)

        finally:
            time.sleep(4)

    if not records:
        raise RuntimeError("No articles collected")

    df = pd.DataFrame(records)

    df = df.drop_duplicates(subset=["url"])
    df = df.drop_duplicates(subset=["title"])

    OUTPUT_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    if OUTPUT_PATH.exists():
        print("Output already exists. Not overwriting.")
        return

    df.to_csv(
        OUTPUT_PATH,
        index=False,
        encoding="utf-8-sig",
    )

    print("\nTOTAL:", len(df))

    print("\nCATEGORY DISTRIBUTION:")
    print(df["category"].value_counts())

    print("\nSaved to:", OUTPUT_PATH)
    print("ARXIV COLLECTION COMPLETED")

if __name__ == "__main__":
    collect()
