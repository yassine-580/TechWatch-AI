from pathlib import Path
import pandas as pd

ROOT = Path("machine_learning/datasets/processed")

INPUT = ROOT / "rss_unified_review.csv"
OUTPUT = ROOT / "rss_v3_review.csv"

SEED = 42

def main():

    if OUTPUT.exists():
        raise FileExistsError(
            "V3 dataset already exists. Existing annotations preserved."
        )

    df = pd.read_csv(
        INPUT,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    assert len(df) == 492

    for column in ("id", "url", "text_hash"):
        assert df[column].is_unique

    df["dataset_role"] = "development"

    test_indices = []

    targets = {
        "specialized_rss": 62,
        "huggingface": 38,
    }

    for origin, count in targets.items():

        candidates = df[
            (df["dataset_origin"] == origin)
            & (df["review_status"] == "pending")
        ]

        assert len(candidates) >= count

        selected = candidates.sample(
            n=count,
            random_state=SEED,
        )

        test_indices.extend(selected.index.tolist())

    df.loc[test_indices, "dataset_role"] = "test"

    development = df[df["dataset_role"] == "development"]
    test = df[df["dataset_role"] == "test"]

    assert len(development) == 392
    assert len(test) == 100

    assert set(development["id"]).isdisjoint(test["id"])
    assert set(development["text_hash"]).isdisjoint(test["text_hash"])

    assert not test["dataset_origin"].eq("original_rss").any()
    assert test["review_status"].eq("pending").all()
    assert test["category"].eq("").all()

    df.to_csv(
        OUTPUT,
        index=False,
        encoding="utf-8-sig",
    )

    print("DATASET V3 CREATED")
    print("\nDataset roles:")
    print(df["dataset_role"].value_counts())

    print("\nOrigin distribution:")
    print(pd.crosstab(
        df["dataset_origin"],
        df["dataset_role"],
    ))

    print("\nReview status:")
    print(df["review_status"].value_counts())

    print("\nOriginal dataset preserved.")
    print("Saved to:", OUTPUT)


if __name__ == "__main__":
    main()
