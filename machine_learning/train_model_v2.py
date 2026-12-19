import json
import time
import hashlib
from pathlib import Path

import joblib
import pandas as pd
import sklearn

from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

from sklearn.model_selection import (
    GridSearchCV,
    StratifiedGroupKFold,
)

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
    "machine_learning/datasets/processed/splits_v2"
)

ARTIFACT_DIR = Path("machine_learning/artifacts")
RESULT_DIR = Path("machine_learning/results")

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


def load(name):

    return pd.read_csv(
        DATA_DIR / f"{name}.csv",
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )


def evaluate(model, df, name):

    predictions = model.predict(df["text"])

    metrics = {
        "accuracy": float(
            accuracy_score(df["category"], predictions)
        ),
        "precision_macro": float(
            precision_score(
                df["category"],
                predictions,
                labels=CATEGORIES,
                average="macro",
                zero_division=0,
            )
        ),
        "recall_macro": float(
            recall_score(
                df["category"],
                predictions,
                labels=CATEGORIES,
                average="macro",
                zero_division=0,
            )
        ),
        "f1_macro": float(
            f1_score(
                df["category"],
                predictions,
                labels=CATEGORIES,
                average="macro",
                zero_division=0,
            )
        ),
    }

    print("\nEVALUATION:", name)

    for key, value in metrics.items():
        print(f"{key:20s}: {value:.4f}")

    report = classification_report(
        df["category"],
        predictions,
        labels=CATEGORIES,
        zero_division=0,
    )

    print(report)

    matrix = confusion_matrix(
        df["category"],
        predictions,
        labels=CATEGORIES,
    )

    pd.DataFrame(
        matrix,
        index=CATEGORIES,
        columns=CATEGORIES,
    ).to_csv(
        RESULT_DIR / f"confusion_matrix_v2_{name}.csv",
        encoding="utf-8-sig",
    )

    (
        RESULT_DIR / f"classification_report_v2_{name}.txt"
    ).write_text(report, encoding="utf-8")

    return metrics


def main():

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    model_path = ARTIFACT_DIR / "techwatch_ml_v2.joblib"

    if model_path.exists():
        raise FileExistsError(
            "V2 model already exists."
        )

    train = load("train")
    validation = load("validation")
    validation_short = load("validation_short")

    assert len(train) == 2238
    assert train["parent_id"].nunique() == 560

    assert train["category"].isin(CATEGORIES).all()

    assert set(train["parent_id"]).isdisjoint(
        validation["id"]
    )

    assert set(validation["id"]) == set(
        validation_short["id"]
    )

    assert (
        train.groupby("parent_id")["category"]
        .nunique()
        .eq(1)
        .all()
    )

    pipeline = Pipeline([
        (
            "tfidf",
            TfidfVectorizer(
                lowercase=True,
                strip_accents="unicode",
                max_features=30000,
                max_df=0.95,
            ),
        ),
        (
            "classifier",
            LogisticRegression(
                max_iter=3000,
                random_state=SEED,
            ),
        ),
    ])

    param_grid = {
        "tfidf__ngram_range": [(1, 1), (1, 2)],
        "tfidf__min_df": [1, 2],
        "tfidf__sublinear_tf": [True, False],
        "classifier__C": [0.1, 1, 5, 10, 20],
        "classifier__class_weight": [
            None,
            "balanced",
        ],
    }

    cv = StratifiedGroupKFold(
        n_splits=5,
        shuffle=True,
        random_state=SEED,
    )

    folds = list(cv.split(
        train["text"],
        train["category"],
        groups=train["parent_id"],
    ))

    print("=" * 65)
    print("TECHWATCH AI - V2 HYPERPARAMETER OPTIMIZATION")
    print("=" * 65)

    for number, (train_idx, val_idx) in enumerate(
        folds, start=1
    ):

        train_groups = set(
            train.iloc[train_idx]["parent_id"]
        )

        val_groups = set(
            train.iloc[val_idx]["parent_id"]
        )

        assert train_groups.isdisjoint(val_groups)

        assert set(
            train.iloc[train_idx]["category"]
        ) == set(CATEGORIES)

        assert set(
            train.iloc[val_idx]["category"]
        ) == set(CATEGORIES)

        print(
            f"Fold {number}: "
            f"train groups={len(train_groups)}, "
            f"validation groups={len(val_groups)}, "
            "overlap=0"
        )

    search = GridSearchCV(
        estimator=pipeline,
        param_grid=param_grid,
        scoring="f1_macro",
        cv=folds,
        n_jobs=2,
        verbose=2,
        refit=True,
        return_train_score=True,
        error_score="raise",
    )

    start = time.perf_counter()

    search.fit(
        train["text"],
        train["category"],
        groups=train["parent_id"],
    )

    elapsed = time.perf_counter() - start

    model = search.best_estimator_

    print("\nBEST PARAMETERS:")

    for name, value in search.best_params_.items():
        print(name, "=", value)

    print(
        "\nBest cross-validation F1:",
        round(search.best_score_, 4),
    )

    print(
        "Optimization time:",
        round(elapsed, 2),
        "seconds",
    )

    cv_results = pd.DataFrame(search.cv_results_)

    cv_results.sort_values(
        "rank_test_score"
    ).to_csv(
        RESULT_DIR / "grid_search_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )

    full_metrics = evaluate(
        model,
        validation,
        "full",
    )

    short_metrics = evaluate(
        model,
        validation_short,
        "short",
    )

    # Compare V1 and V2 on the same validation texts.
    v1_path = ARTIFACT_DIR / "techwatch_ml_v1.joblib"

    v1_metadata = json.loads(
        (ARTIFACT_DIR / "techwatch_ml_v1_metadata.json")
        .read_text(encoding="utf-8")
    )

    assert hashlib.sha256(
        v1_path.read_bytes()
    ).hexdigest() == v1_metadata["model_sha256"]

    assert (
        sklearn.__version__
        == v1_metadata["sklearn_version"]
    )

    v1 = joblib.load(v1_path)

    comparison = []

    for name, estimator in [
        ("V1", v1),
        ("V2", model),
    ]:

        for dataset, df in [
            ("full", validation),
            ("short", validation_short),
        ]:

            predictions = estimator.predict(
                df["text"]
            )

            comparison.append({
                "model": name,
                "dataset": dataset,
                "accuracy": float(
                    accuracy_score(
                        df["category"],
                        predictions,
                    )
                ),
                "f1_macro": float(
                    f1_score(
                        df["category"],
                        predictions,
                        labels=CATEGORIES,
                        average="macro",
                        zero_division=0,
                    )
                ),
            })

    comparison_df = pd.DataFrame(comparison)

    print("\nV1 VS V2 COMPARISON:")

    print(
        comparison_df.to_string(
            index=False,
            float_format=lambda value: f"{value:.4f}",
        )
    )

    comparison_df.to_csv(
        RESULT_DIR / "comparison_v1_v2.csv",
        index=False,
        encoding="utf-8-sig",
    )

    joblib.dump(
        model,
        model_path,
        compress=3,
    )

    metadata = {
        "model_version": "v2",
        "selected_model": "Logistic Regression",
        "sklearn_version": sklearn.__version__,
        "categories": CATEGORIES,
        "random_seed": SEED,
        "dataset_source": "arXiv",
        "label_origin": "source_weak_label",
        "human_validated": False,
        "original_training_documents": 560,
        "augmented_training_examples": len(train),
        "validation_documents": len(validation),
        "cv_folds": 5,
        "configurations": len(cv_results),
        "best_parameters": search.best_params_,
        "best_cv_f1_macro": float(search.best_score_),
        "optimization_seconds": elapsed,
        "validation_full_metrics": full_metrics,
        "validation_short_metrics": short_metrics,
        "evaluation_type": "weak_label_validation",
        "independent_rss_test_completed": False,
        "model_sha256": hashlib.sha256(
            model_path.read_bytes()
        ).hexdigest(),
    }

    (
        ARTIFACT_DIR / "techwatch_ml_v2_metadata.json"
    ).write_text(
        json.dumps(
            metadata,
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    print("\nModel saved:", model_path)
    print("V1 model preserved.")
    print("Original test set not used.")
    print("No Gemini API calls.")
    print("V2 TRAINING COMPLETED")


if __name__ == "__main__":
    main()
