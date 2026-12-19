from pathlib import Path
import pandas as pd

from machine_learning.collect_rss_dataset import (
    clean_text,
    canonical_url,
    fingerprint,
)

RAW = Path("machine_learning/datasets/raw")

PROCESSED = Path(
    "machine_learning/datasets/processed"
)

OUTPUT = PROCESSED / "rss_unified_review.csv"

SEED = 42

INPUTS = {
    "original_rss": "techwatch_ml_raw.csv",
    "specialized_rss": "rss_specialized.csv",
    "huggingface": "huggingface_titles.csv",
}


def main():

    if OUTPUT.exists():
        raise FileExistsError(
            "Unified dataset already exists."
        )

    frames = []

    for origin, filename in INPUTS.items():

        df = pd.read_csv(
            RAW / filename,
            encoding="utf-8-sig",
            keep_default_na=False,
            dtype=str,
        )

        df = df[[
            "id",
            "title",
            "content",
            "source",
            "url",
            "published_at",
        ]].copy()

        df["dataset_origin"] = origin

        frames.append(df)

        print(
            "Loaded:", filename,
            "| Documents:", len(df)
        )

    df = pd.concat(
        frames,
        ignore_index=True,
    )

    initial_count = len(df)

    df["title"] = df["title"].map(clean_text)
    df["content"] = df["content"].map(clean_text)
    df["url"] = df["url"].map(canonical_url)

    df = df[
        df["title"].str.strip().ne("")
        & df["url"].str.strip().ne("")
        & df["id"].str.strip().ne("")
    ].copy()

    print(
        "\nInvalid rows removed:",
        initial_count - len(df)
    )

    df["title_hash"] = df["title"].map(
        fingerprint
    )

    df["text_hash"] = (
        df["title"] + "\n" + df["content"]
    ).map(fingerprint)

    # Prefer records containing more information.
    df["content_length"] = df["content"].str.len()

    df = df.sort_values(
        "content_length",
        ascending=False,
        kind="stable",
    )

    for column in (
        "id",
        "url",
        "title_hash",
        "text_hash",
    ):

        before = len(df)

        df = df.drop_duplicates(
            subset=[column],
            keep="first",
        )

        print(
            "Duplicates removed by",
            column,
            ":",
            before - len(df),
        )

    df["text_format"] = df["content"].apply(
        lambda text:
        "title_only"
        if not text.strip()
        else "title_and_content"
    )

    df["category"] = ""
    df["review_status"] = "pending"
    df["reviewer"] = ""
    df["label_origin"] = "unreviewed"

    # All current documents are development candidates.
    # The final test will use a new independent corpus.
    df["dataset_role"] = "development"

    df = df.sample(
        frac=1,
        random_state=SEED,
    ).reset_index(drop=True)

    assert df["id"].is_unique
    assert df["url"].is_unique
    assert df["title_hash"].is_unique
    assert df["text_hash"].is_unique
    assert df["category"].eq("").all()

    df = df.drop(
        columns=["title_hash"]
    )

    PROCESSED.mkdir(
        parents=True,
        exist_ok=True,
    )

    df.to_csv(
        OUTPUT,
        encoding="utf-8-sig",
        index=False,
    )

    print("\n" + "=" * 65)
    print("TECHWATCH AI - UNIFIED RSS DATASET")
    print("=" * 65)

    print("\nInitial documents:", initial_count)
    print("Final unique documents:", len(df))

    print("\nDataset origin:")
    print(df["dataset_origin"].value_counts())

    print("\nText format:")
    print(df["text_format"].value_counts())

    print("\nSources:")
    print(df["source"].value_counts())

    print("\nReview status:")
    print(df["review_status"].value_counts())

    print("\nContent length statistics:")

    print(
        df.loc[
            df["content_length"].gt(0),
            "content_length"
        ].describe()
    )

    print("\nMissing publication dates:")
    print(
        df["published_at"].str.strip().eq("").sum()
    )

    print("\nValidated categories:",
          df["category"].ne("").sum())

    print("\nSaved to:", OUTPUT)

    print("Original datasets preserved.")
    print("No SQLite modifications.")
    print("No Gemini API calls.")
    print("UNIFIED RSS DATASET COMPLETED")


if __name__ == "__main__":
    main()
