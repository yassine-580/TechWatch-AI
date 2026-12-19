import pandas as pd
from pathlib import Path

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

RAW_PATH = Path(
    "machine_learning/datasets/raw/techwatch_ml_raw.csv"
)

OUTPUT_PATH = Path(
    "machine_learning/datasets/processed/techwatch_labeled.csv"
)

if OUTPUT_PATH.exists():
    df = pd.read_csv(
        OUTPUT_PATH,
        encoding="utf-8-sig",
        keep_default_na=False,
    )
else:
    df = pd.read_csv(
        RAW_PATH,
        encoding="utf-8-sig",
        keep_default_na=False,
    )

def save():
    OUTPUT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = OUTPUT_PATH.with_suffix(".tmp")

    df.to_csv(
        temporary_path,
        index=False,
        encoding="utf-8-sig",
    )

    temporary_path.replace(OUTPUT_PATH)

print("=" * 60)
print("TECHWATCH AI - DATA ANNOTATION")
print("=" * 60)

try:
    reviewed = 0

    for index, article in df.iterrows():

        if article["category"] in CATEGORIES:
            continue

        print("\n" + "=" * 60)
        print("ARTICLE ID:", article["id"])
        print("TITLE:", article["title"])
        print("CONTENT:", article["content"])
        print("=" * 60)

        for number, category in enumerate(
            CATEGORIES, start=1
        ):
            print(f"{number}. {category}")

        print("0. Skip article")
        print("q. Save and quit")

        while True:
            choice = input("\nCategory: ").strip()

            if choice in (
                "0", "q", "1", "2", "3", "4",
                "5", "6", "7", "8"
            ):
                break

            print("Invalid choice.")

        if choice == "q":
            break

        if choice == "0":
            continue

        category = CATEGORIES[int(choice) - 1]

        df.at[index, "category"] = category
        df.at[index, "label_origin"] = "human"

        save()

        reviewed += 1

        print("Saved:", category)

        if reviewed >= 20:
            print("Batch of 20 annotations completed.")
            break

except KeyboardInterrupt:
    print("\nAnnotation interrupted.")

finally:
    save()

    labeled = df["category"].isin(CATEGORIES)

    print("\n" + "=" * 60)
    print("ANNOTATION STATISTICS")
    print("=" * 60)

    print("Total articles:", len(df))
    print("Labeled:", int(labeled.sum()))
    print("Remaining:", int((~labeled).sum()))

    print("\nCategory distribution:")

    print(
        df.loc[labeled, "category"]
        .value_counts()
        .reindex(CATEGORIES, fill_value=0)
    )

    print("\nSaved to:", OUTPUT_PATH)
