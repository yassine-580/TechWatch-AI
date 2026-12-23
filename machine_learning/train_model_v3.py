from pathlib import Path
import hashlib
import json

import joblib
import pandas as pd
import sklearn

from sklearn.feature_extraction.text import (
    TfidfVectorizer,
    HashingVectorizer,
)
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


ROOT = Path("machine_learning")
DATA = ROOT / "datasets/processed"
ARTIFACTS = ROOT / "artifacts"

MODEL_PATH = ARTIFACTS / "techwatch_ml_v3.joblib"
METADATA_PATH = ARTIFACTS / "techwatch_ml_v3_metadata.json"

CATEGORIES = [
    "Intelligence artificielle",
    "Cybersecurite",
    "Cloud Computing",
    "Developpement logiciel",
    "Data Science",
    "DevOps",
    "Reseaux et IoT",
    "Autre",
]

SEED = 42


def load(path):
    return pd.read_csv(
        path,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )


def normalize(value):
    return " ".join(value.casefold().split())


def main():

    if MODEL_PATH.exists() or METADATA_PATH.exists():
        raise FileExistsError("V3 artifacts already exist.")

    rss = load(DATA / "rss_v3_preannotated.csv")
    arxiv = load(DATA / "splits_v1/train.csv")

    development = rss[rss["dataset_role"] == "development"]
    test = rss[rss["dataset_role"] == "test"]

    assert set(development["id"]).isdisjoint(test["id"])

    human = development[
        development["review_status"] == "validated"
    ].copy()

    pseudo = development[
        (development["review_status"] == "pending")
        & (development["ai_annotation_origin"] == "ai_preannotation")
        & (development["ai_needs_review"] == "false")
    ].copy()

    pseudo["category"] = pseudo["ai_suggested_category"]

    # Higher weights for more relevant and more reliable labels.
    human["sample_weight"] = 1.5
    human["training_origin"] = "human_validated"

    pseudo["sample_weight"] = 0.8
    pseudo["training_origin"] = "ai_preannotation"

    arxiv["sample_weight"] = 0.4
    arxiv["training_origin"] = "arxiv_weak_label"

    train = pd.concat(
        [human, pseudo, arxiv],
        ignore_index=True,
    )

    original_count = len(train)

    train = train[
        train["category"].isin(CATEGORIES)
        & train["title"].str.strip().ne("")
    ].copy()

    train["title_key"] = train["title"].map(normalize)
    train["content_key"] = train["content"].map(normalize)

    test_titles = set(test["title"].map(normalize))

    test_contents = {
        content
        for content in test["content"].map(normalize)
        if content
    }

    # Remove exact overlaps with the independent test set.
    train = train[
        ~train["title_key"].isin(test_titles)
        & ~train["content_key"].isin(test_contents)
    ].copy()

    # Detect near-duplicate titles without fitting on the test set.
    hasher = HashingVectorizer(
        analyzer="char",
        ngram_range=(3, 5),
        n_features=2**18,
        alternate_sign=False,
        norm="l2",
    )

    train_vectors = hasher.transform(train["title_key"])
    test_vectors = hasher.transform(test["title"].map(normalize))

    similarity = (
        train_vectors @ test_vectors.T
    ).toarray()

    train = train.loc[
        similarity.max(axis=1) < 0.88
    ].copy()

    # Prefer human annotations, then RSS, then arXiv.
    train = train.drop_duplicates(
        subset=["title_key"],
        keep="first",
    )

    has_content = train["content_key"].ne("")

    train = pd.concat([
        train[has_content].drop_duplicates(
            subset=["content_key"],
            keep="first",
        ),
        train[~has_content],
    ], ignore_index=True)

    train["text"] = (
        train["title"] + "\n" + train["content"]
    ).str.strip()

    assert set(train["category"]) == set(CATEGORIES)

    print("=" * 65)
    print("TECHWATCH AI - ML V3 TRAINING")
    print("=" * 65)

    print("Initial candidates:", original_count)
    print("Final training documents:", len(train))
    print("Removed candidates:", original_count - len(train))
    print("Independent test documents:", len(test))

    print("\nTRAINING ORIGINS:")
    print(train["training_origin"].value_counts())

    print("\nCATEGORY DISTRIBUTION:")
    print(train["category"].value_counts())

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            min_df=2,
            max_features=50000,
            sublinear_tf=True,
        )),
        ("classifier", LogisticRegression(
            C=5.0,
            class_weight="balanced",
            max_iter=2000,
            random_state=SEED,
        )),
    ])

    model.fit(
        train["text"],
        train["category"],
        classifier__sample_weight=train["sample_weight"],
    )

    ARTIFACTS.mkdir(
        parents=True,
        exist_ok=True,
    )

    joblib.dump(model, MODEL_PATH, compress=3)

    metadata = {
        "model_version": "v3",
        "selected_model": "Logistic Regression",
        "sklearn_version": sklearn.__version__,
        "categories": CATEGORIES,
        "random_seed": SEED,
        "training_documents": len(train),
        "initial_candidates": original_count,
        "training_origins":
            train["training_origin"].value_counts().to_dict(),
        "category_distribution":
            train["category"].value_counts().to_dict(),
        "sample_weights": {
            "human_validated": 1.5,
            "ai_preannotation": 0.8,
            "arxiv_weak_label": 0.4,
        },
        "test_documents": len(test),
        "independent_rss_test_completed": False,
        "evaluation_type": "pending_independent_evaluation",
        "model_sha256": hashlib.sha256(
            MODEL_PATH.read_bytes()
        ).hexdigest(),
    }

    METADATA_PATH.write_text(
        json.dumps(
            metadata,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\nVOCABULARY SIZE:",
          len(model.named_steps["tfidf"].vocabulary_))

    print("MODEL SAVED:", MODEL_PATH)
    print("METADATA SAVED:", METADATA_PATH)

    print("\nML V3 TRAINING COMPLETED")


if __name__ == "__main__":
    main()
