from pathlib import Path
import pandas as pd
import re
import hashlib

PATH = Path(
    "machine_learning/datasets/raw/arxiv_enriched.csv"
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

df = pd.read_csv(
    PATH,
    encoding="utf-8-sig",
    keep_default_na=False,
    dtype=str,
)

def normalize(text):
    return " ".join(str(text).casefold().split())

def fingerprint(text):
    return hashlib.sha256(
        normalize(text).encode("utf-8")
    ).hexdigest()

print("=" * 65)
print("TECHWATCH AI - ARXIV DATASET AUDIT")
print("=" * 65)

print("\nDataset shape:")
print(df.shape)

print("\nCategory distribution:")
print(
    df["category"]
    .value_counts()
    .reindex(CATEGORIES, fill_value=0)
)

print("\nEmpty values:")
for column in df.columns:
    count = df[column].str.strip().eq("").sum()
    print(column, ":", count)

print("\nUnknown categories:")
unknown = df.loc[
    ~df["category"].isin(CATEGORIES),
    "category"
]
print(unknown.value_counts())

print("\nDuplicate IDs:")
print(df["id"].duplicated().sum())

print("\nDuplicate URLs:")
print(df["url"].duplicated().sum())

print("\nNormalized duplicate titles:")
print(
    df["title"].map(normalize)
    .duplicated().sum()
)

df["text_hash"] = (
    df["title"] + " " + df["content"]
).map(fingerprint)

print("\nDuplicate text fingerprints:")
print(df["text_hash"].duplicated().sum())

print("\nConflicting labels:")
conflicts = (
    df.groupby("text_hash")["category"]
    .nunique()
    .gt(1)
)
print(int(conflicts.sum()))

print("\nContent length statistics:")
print(df["content"].str.len().describe())

print("\nLabel origin:")
print(df["label_origin"].value_counts())

print("\nSource category mapping:")
print(
    pd.crosstab(
        df["category"],
        df["source_category"]
    ).to_string()
)

print("\nSAMPLE ARTICLES BY CATEGORY:")

for category in CATEGORIES:

    subset = df[df["category"] == category]

    print("\nCATEGORY:", category)

    if subset.empty:
        continue

    sample = subset.sample(
        n=min(3, len(subset)),
        random_state=42,
    )

    for _, article in sample.iterrows():

        print("\nID:", article["id"])
        print("TITLE:", article["title"])
        print(
            "CONTENT:",
            article["content"][:400]
        )
        print(
            "SOURCE CATEGORY:",
            article["source_category"]
        )

print("\nDATASET QUALITY AUDIT COMPLETED")
