from pathlib import Path
import pandas as pd

INPUT = Path(
    "machine_learning/datasets/raw/arxiv_enriched.csv"
)

OUTPUT = Path(
    "machine_learning/datasets/processed/arxiv_review.csv"
)

CATEGORIES = (
    "Intelligence artificielle",
    "Cybersecurite",
    "Cloud Computing",
    "Developpement logiciel",
    "Data Science",
    "DevOps",
    "Reseaux et IoT",
    "Autre",
)

def main():

    if OUTPUT.exists():
        print("Review dataset already exists.")
        return

    df = pd.read_csv(
        INPUT,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    assert df["id"].is_unique
    assert df["url"].is_unique
    assert df["category"].isin(CATEGORIES).all()
    assert df["title"].str.strip().ne("").all()
    assert df["content"].str.strip().ne("").all()

    df["suggested_category"] = df["category"]
    df["validated_category"] = ""
    df["review_status"] = "pending"
    df["reviewer"] = ""

    high_priority = [
        "Cloud Computing",
        "Data Science",
        "DevOps",
        "Autre",
    ]

    df["review_priority"] = df["category"].apply(
        lambda category:
        "high" if category in high_priority
        else "normal"
    )

    OUTPUT.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        OUTPUT,
        index=False,
        encoding="utf-8-sig",
    )

    print("Total documents:", len(df))

    print("\nReview priority:")
    print(df["review_priority"].value_counts())

    print("\nReview status:")
    print(df["review_status"].value_counts())

    print("\nSaved to:", OUTPUT)

    print("REVIEW DATASET PREPARATION COMPLETED")

if __name__ == "__main__":
    main()
