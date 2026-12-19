import json
import time
import hashlib
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.linear_model import LogisticRegression
from sklearn.svm import LinearSVC

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix,
)

SEED = 42

DATA_DIR = Path(
    "machine_learning/datasets/processed/splits_v1"
)

ARTIFACT_DIR = Path(
    "machine_learning/artifacts"
)

RESULT_DIR = Path(
    "machine_learning/results"
)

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

MODELS = {
    "Naive Bayes": MultinomialNB(alpha=1.0),

    "Logistic Regression": LogisticRegression(
        max_iter=2000,
        random_state=SEED,
    ),

    "Linear SVM": LinearSVC(
        random_state=SEED,
        max_iter=10000,
    ),
}


def load_split(name):

    df = pd.read_csv(
        DATA_DIR / f"{name}.csv",
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    assert df["id"].is_unique
    assert df["category"].isin(CATEGORIES).all()

    assert df["text"].str.strip().ne("").all()

    return df


def build_pipeline(classifier):

    return Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                ngram_range=(1, 2),
                min_df=2,
                max_df=0.95,
                max_features=30000,
                sublinear_tf=True,
            ),
        ),
        (
            "classifier",
            clone(classifier),
        ),
    ])


def calculate_metrics(y_true, y_pred):

    return {
        "accuracy": float(
            accuracy_score(y_true, y_pred)
        ),

        "precision_macro": float(
            precision_score(
                y_true,
                y_pred,
                labels=CATEGORIES,
                average="macro",
                zero_division=0,
            )
        ),

        "recall_macro": float(
            recall_score(
                y_true,
                y_pred,
                labels=CATEGORIES,
                average="macro",
                zero_division=0,
            )
        ),

        "f1_macro": float(
            f1_score(
                y_true,
                y_pred,
                labels=CATEGORIES,
                average="macro",
                zero_division=0,
            )
        ),
    }


def print_metrics(metrics):

    for name, value in metrics.items():
        print(f"{name:20s}: {value:.4f}")


def main():

    ARTIFACT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    RESULT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    model_path = ARTIFACT_DIR / "techwatch_ml_v1.joblib"

    if model_path.exists():
        raise FileExistsError(
            "Model already exists. Refusing to overwrite."
        )

    train = load_split("train")
    validation = load_split("validation")

    assert len(train) == 560
    assert len(validation) == 120

    assert set(train["id"]).isdisjoint(
        validation["id"]
    )

    assert set(train["text_hash"]).isdisjoint(
        validation["text_hash"]
    )

    print("=" * 65)
    print("TECHWATCH AI - MACHINE LEARNING TRAINING")
    print("=" * 65)

    print("Training documents:", len(train))
    print("Validation documents:", len(validation))
    print("Categories:", len(CATEGORIES))
    print("Scikit-learn:", sklearn.__version__)
    print("Random seed:", SEED)

    results = []

    for name, classifier in MODELS.items():

        print("\n" + "=" * 65)
        print("TRAINING:", name)
        print("=" * 65)

        pipeline = build_pipeline(classifier)

        start = time.perf_counter()

        pipeline.fit(
            train["text"],
            train["category"],
        )

        training_time = time.perf_counter() - start

        predictions = pipeline.predict(
            validation["text"]
        )

        metrics = calculate_metrics(
            validation["category"],
            predictions,
        )

        vocabulary_size = len(
            pipeline.named_steps["tfidf"].vocabulary_
        )

        print_metrics(metrics)

        print(
            "Training time:",
            round(training_time, 4),
            "seconds",
        )

        print("Vocabulary size:", vocabulary_size)

        results.append({
            "model": name,
            **metrics,
            "training_seconds": training_time,
            "vocabulary_size": vocabulary_size,
        })

    comparison = pd.DataFrame(results)

    comparison = comparison.sort_values(
        ["f1_macro", "accuracy", "model"],
        ascending=[False, False, True],
    )

    comparison.to_csv(
        RESULT_DIR / "validation_comparison_v1.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print("\nVALIDATION COMPARISON:")

    print(
        comparison.to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    best_name = comparison.iloc[0]["model"]

    print("\nSELECTED MODEL:", best_name)

    # Refit the selected model on train + validation.
    development = pd.concat(
        [train, validation],
        ignore_index=True,
    )

    final_pipeline = build_pipeline(
        MODELS[best_name]
    )

    start = time.perf_counter()

    final_pipeline.fit(
        development["text"],
        development["category"],
    )

    final_training_seconds = (
        time.perf_counter() - start
    )

    # The test set is loaded only after model selection.
    test = load_split("test")

    assert len(test) == 120

    assert set(development["id"]).isdisjoint(
        test["id"]
    )

    assert set(development["text_hash"]).isdisjoint(
        test["text_hash"]
    )

    test_predictions = final_pipeline.predict(
        test["text"]
    )

    test_metrics = calculate_metrics(
        test["category"],
        test_predictions,
    )

    print("\n" + "=" * 65)
    print("FINAL INTERNAL TEST RESULTS")
    print("=" * 65)

    print_metrics(test_metrics)

    report = classification_report(
        test["category"],
        test_predictions,
        labels=CATEGORIES,
        zero_division=0,
    )

    print("\nCLASSIFICATION REPORT:")
    print(report)

    matrix = confusion_matrix(
        test["category"],
        test_predictions,
        labels=CATEGORIES,
    )

    matrix_df = pd.DataFrame(
        matrix,
        index=CATEGORIES,
        columns=CATEGORIES,
    )

    print("\nCONFUSION MATRIX:")
    print(matrix_df.to_string())

    matrix_df.to_csv(
        RESULT_DIR / "confusion_matrix_v1.csv",
        encoding="utf-8-sig",
    )

    (
        RESULT_DIR / "classification_report_v1.txt"
    ).write_text(
        report,
        encoding="utf-8",
    )

    metadata = {
        "model_version": "v1",
        "selected_model": best_name,
        "selection_metric": "f1_macro",
        "random_seed": SEED,
        "sklearn_version": sklearn.__version__,
        "categories": CATEGORIES,
        "dataset_source": "arXiv",
        "label_origin": "source_weak_label",
        "evaluation_type": "internal_weak_label_test",
        "human_validated": False,
        "train_count": len(train),
        "validation_count": len(validation),
        "final_training_count": len(development),
        "test_count": len(test),
        "final_training_seconds": final_training_seconds,
        "validation_results": results,
        "test_metrics": test_metrics,
        "split_sha256": {
            name: hashlib.sha256(
                (DATA_DIR / f"{name}.csv").read_bytes()
            ).hexdigest()
            for name in ("train", "validation", "test")
        },
    }

    joblib.dump(
        final_pipeline,
        model_path,
        compress=3,
    )

    metadata["model_sha256"] = hashlib.sha256(
        model_path.read_bytes()
    ).hexdigest()

    metadata_path = (
        ARTIFACT_DIR / "techwatch_ml_v1_metadata.json"
    )

    metadata_path.write_text(
        json.dumps(
            metadata,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\nModel saved:", model_path)
    print("Metadata saved:", metadata_path)
    print("Results directory:", RESULT_DIR)

    print("\nML TRAINING COMPLETED")


if __name__ == "__main__":
    main()
