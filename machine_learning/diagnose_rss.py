import json
import hashlib
import joblib
import pandas as pd
import numpy as np
from pathlib import Path

ARTIFACTS = Path("machine_learning/artifacts")

INPUT = Path(
    "machine_learning/datasets/raw/techwatch_ml_raw.csv"
)

OUTPUT = Path(
    "machine_learning/datasets/processed/rss_predictions_v1.csv"
)

model_path = ARTIFACTS / "techwatch_ml_v1.joblib"

metadata = json.loads(
    (ARTIFACTS / "techwatch_ml_v1_metadata.json")
    .read_text(encoding="utf-8")
)

assert hashlib.sha256(
    model_path.read_bytes()
).hexdigest() == metadata["model_sha256"]

model = joblib.load(model_path)

df = pd.read_csv(
    INPUT,
    encoding="utf-8-sig",
    keep_default_na=False,
    dtype=str,
)

texts = df["title"] + "\n" + df["content"]

start = __import__("time").perf_counter()

predictions = model.predict(texts)
probabilities = model.predict_proba(texts)

elapsed = __import__("time").perf_counter() - start

df["ml_category"] = predictions
df["ml_probability"] = probabilities.max(axis=1)

sorted_probs = np.sort(probabilities, axis=1)

df["probability_margin"] = (
    sorted_probs[:, -1] - sorted_probs[:, -2]
)

print("=" * 65)
print("TECHWATCH AI - RSS MODEL DIAGNOSTIC")
print("=" * 65)

print("\nTotal articles:", len(df))

print("\nPredicted category distribution:")
print(df["ml_category"].value_counts())

print("\nProbability statistics:")
print(df["ml_probability"].describe())

print("\nProbability margin statistics:")
print(df["probability_margin"].describe())

print("\nProbability below 30%:")
print(int(df["ml_probability"].lt(0.30).sum()))

print("\nAverage inference time (ms):")
print(round(elapsed / len(df) * 1000, 3))

print("\nFirst 20 predictions:")

for _, row in df.head(20).iterrows():

    print("\nID:", row["id"])
    print("TITLE:", row["title"])
    print("ML CATEGORY:", row["ml_category"])
    print(
        "PROBABILITY:",
        f'{row["ml_probability"]:.2%}'
    )

    if row["gemini_category"]:
        print("GEMINI:", row["gemini_category"])

df.to_csv(
    OUTPUT,
    index=False,
    encoding="utf-8-sig",
)

print("\nSaved to:", OUTPUT)
print("RSS DIAGNOSTIC COMPLETED")
