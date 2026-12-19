from pathlib import Path
import pandas as pd

INPUT = Path(
    "machine_learning/datasets/processed/splits_v1"
)

OUTPUT = Path(
    "machine_learning/datasets/processed/splits_v2"
)

def load(name):
    return pd.read_csv(
        INPUT / f"{name}.csv",
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

def shorten(text, limit):
    if len(text) <= limit:
        return text

    return text[:limit].rsplit(" ", 1)[0]

def augment(df):

    records = []

    for _, article in df.iterrows():

        variants = {
            "full": article["content"],
            "short_180": shorten(article["content"], 180),
            "short_350": shorten(article["content"], 350),
            "title_only": "",
        }

        seen = set()

        for name, content in variants.items():

            text = (
                article["title"] + "\n" + content
            ).strip()

            if text in seen:
                continue

            seen.add(text)

            records.append({
                "id": f'{article["id"]}-{name}',
                "parent_id": article["id"],
                "text": text,
                "category": article["category"],
                "variant": name,
                "label_origin": article["label_origin"],
            })

    return pd.DataFrame(records)

def main():

    if OUTPUT.exists():
        raise FileExistsError(
            "V2 splits already exist."
        )

    train = load("train")
    validation = load("validation")
    test = load("test")

    augmented = augment(train)

    train_ids = set(augmented["parent_id"])

    assert train_ids.isdisjoint(validation["id"])
    assert train_ids.isdisjoint(test["id"])

    assert augmented["id"].is_unique

    OUTPUT.mkdir(parents=True)

    augmented.to_csv(
        OUTPUT / "train.csv",
        index=False,
        encoding="utf-8-sig",
    )

    # Additional short-text validation view.
    validation_short = validation.copy()

    validation_short["text"] = (
        validation_short["title"] + "\n" +
        validation_short["content"].map(
            lambda text: shorten(text, 180)
        )
    )

    validation_short.to_csv(
        OUTPUT / "validation_short.csv",
        index=False,
        encoding="utf-8-sig",
    )

    validation.to_csv(
        OUTPUT / "validation.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print("Original training documents:", len(train))
    print("Augmented training examples:", len(augmented))
    print("Unique training documents:",
          augmented["parent_id"].nunique())

    print("\nVariants:")
    print(augmented["variant"].value_counts())

    print("\nCategory distribution:")
    print(augmented["category"].value_counts())

    print("\nValidation documents:", len(validation))
    print("Short validation documents:",
          len(validation_short))

    print("Parent ID overlap: 0")
    print("Original test set preserved.")
    print("DATA AUGMENTATION COMPLETED")

if __name__ == "__main__":
    main()
