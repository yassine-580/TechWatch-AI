import json
import hashlib
import time
from pathlib import Path

import joblib
import pandas as pd
import sklearn
import numpy as np

ARTIFACTS = Path("machine_learning/artifacts")
PROCESSED = Path("machine_learning/datasets/processed")

INPUT = Path(
    "machine_learning/datasets/raw/techwatch_ml_raw.csv"
)

OUTPUT = PROCESSED / "rss_comparison_v1_v2.csv"

def load_model(version):

    path = ARTIFACTS / f"techwatch_ml_{version}.joblib"

    metadata = json.loads(
        (ARTIFACTS / f"techwatch_ml_{version}_metadata.json")
        .read_text(encoding="utf-8")
    )

    actual_hash = hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

    assert actual_hash == metadata["model_sha256"]

    assert sklearn.__version__ == metadata["sklearn_version"]

    model = joblib.load(path)

    assert set(model.classes_) == set(
        metadata["categories"]
    )

    return model


def main():

    df = pd.read_csv(
        INPUT,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    texts = df["title"] + "\n" + df["content"]

    assert len(df) > 0

    results = []

    for version in ("v1", "v2"):

        model = load_model(version)

        start = time.perf_counter()

        probabilities = model.predict_proba(texts)

        elapsed = time.perf_counter() - start

        predictions = model.classes_[
            probabilities.argmax(axis=1)
        ]

        maximum = probabilities.max(axis=1)

        sorted_probs = np.sort(
            probabilities,
            axis=1,
        )

        margin = (
            sorted_probs[:, -1]
            - sorted_probs[:, -2]
        )

        df[f"{version}_category"] = predictions
        df[f"{version}_probability"] = maximum
        df[f"{version}_margin"] = margin

        results.append({
            "model": version.upper(),
            "articles": len(df),
            "mean_probability": maximum.mean(),
            "mean_margin": margin.mean(),
            "below_30_percent": int(
                (maximum < 0.30).sum()
            ),
            "inference_ms_per_article":
                elapsed / len(df) * 1000,
        })

        print("\nMODEL:", version.upper())

        print("\nCategory distribution:")
        print(
            df[f"{version}_category"]
            .value_counts()
        )

    print("\n" + "=" * 65)
    print("RSS MODEL COMPARISON")
    print("=" * 65)

    print(
        pd.DataFrame(results).to_string(
            index=False,
            float_format=lambda x: f"{x:.4f}",
        )
    )

    agreement = (
        df["v1_category"] == df["v2_category"]
    )

    print("\nModel agreement:")
    print(int(agreement.sum()), "/", len(df))

    print("\nDifferent predictions:")
    print(int((~agreement).sum()))

    print("\nFirst 20 articles:")

    for _, row in df.head(20).iterrows():

        print("\nID:", row["id"])
        print("TITLE:", row["title"])

        for version in ("v1", "v2"):

            print(
                version.upper(),
                ":",
                row[f"{version}_category"],
                f'({row[f"{version}_probability"]:.2%})'
            )

        if row["gemini_category"]:
            print("GEMINI:", row["gemini_category"])

    df.to_csv(
        OUTPUT,
        index=False,
        encoding="utf-8-sig",
    )

    print("\nSaved to:", OUTPUT)
    print("No model retraining.")
    print("No Gemini API calls.")
    print("RSS MODEL COMPARISON COMPLETED")


if __name__ == "__main__":
    main()
