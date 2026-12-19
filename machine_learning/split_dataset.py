from pathlib import Path
import pandas as pd
from sklearn.model_selection import train_test_split
import hashlib

INPUT = Path(
    "machine_learning/datasets/raw/arxiv_enriched.csv"
)

OUTPUT = Path(
    "machine_learning/datasets/processed/splits_v1"
)

SEED = 42

def fingerprint(text):
    normalized = " ".join(text.casefold().split())

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()

def main():

    if OUTPUT.exists():
        raise FileExistsError(
            "Splits already exist. Refusing to overwrite."
        )

    df = pd.read_csv(
        INPUT,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    df["text"] = df["title"] + "\n" + df["content"]

    df["text_hash"] = df["text"].map(fingerprint)

    assert len(df) == 800
    assert df["id"].is_unique
    assert df["text_hash"].is_unique
    assert df["category"].nunique() == 8
    assert df["label_origin"].eq(
        "source_weak_label"
    ).all()

    train, remaining = train_test_split(
        df,
        test_size=0.30,
        random_state=SEED,
        stratify=df["category"],
    )

    validation, test = train_test_split(
        remaining,
        test_size=0.50,
        random_state=SEED,
        stratify=remaining["category"],
    )

    train_ids = set(train["id"])
    validation_ids = set(validation["id"])
    test_ids = set(test["id"])

    assert train_ids.isdisjoint(validation_ids)
    assert train_ids.isdisjoint(test_ids)
    assert validation_ids.isdisjoint(test_ids)

    train_hashes = set(train["text_hash"])
    validation_hashes = set(validation["text_hash"])
    test_hashes = set(test["text_hash"])

    assert train_hashes.isdisjoint(validation_hashes)
    assert train_hashes.isdisjoint(test_hashes)
    assert validation_hashes.isdisjoint(test_hashes)

    assert len(train) + len(validation) + len(test) == len(df)

    OUTPUT.mkdir(parents=True)

    splits = {
        "train": train,
        "validation": validation,
        "test": test,
    }

    for name, subset in splits.items():

        path = OUTPUT / f"{name}.csv"

        subset.to_csv(
            path,
            index=False,
            encoding="utf-8-sig",
        )

        print("\nSPLIT:", name.upper())
        print("Documents:", len(subset))

        print(
            subset["category"]
            .value_counts()
            .sort_index()
        )

        print("Saved:", path)

    print("\nRandom seed:", SEED)
    print("ID overlap: 0")
    print("Exact text overlap: 0")
    print("DATASET SPLIT COMPLETED")

if __name__ == "__main__":
    main()
