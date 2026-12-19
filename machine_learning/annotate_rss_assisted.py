import argparse
import hashlib
import json
from pathlib import Path

import pandas as pd
import joblib
import sklearn

ROOT = Path("machine_learning")

DATA = ROOT / "datasets/processed/rss_v3_review.csv"

MODEL = ROOT / "artifacts/techwatch_ml_v2.joblib"

METADATA = ROOT / "artifacts/techwatch_ml_v2_metadata.json"

CATEGORIES = {
    "1": "Intelligence artificielle",
    "2": "Cybersecurite",
    "3": "Cloud Computing",
    "4": "Developpement logiciel",
    "5": "Data Science",
    "6": "DevOps",
    "7": "Reseaux et IoT",
    "8": "Autre",
}


def load_model():

    metadata = json.loads(
        METADATA.read_text(encoding="utf-8")
    )

    actual_hash = hashlib.sha256(
        MODEL.read_bytes()
    ).hexdigest()

    assert actual_hash == metadata["model_sha256"]

    assert sklearn.__version__ == metadata["sklearn_version"]

    # Load only our own trusted model.
    model = joblib.load(MODEL)

    assert set(model.classes_) == set(CATEGORIES.values())

    return model


def save(df):

    temporary = DATA.with_suffix(".tmp")

    df.to_csv(
        temporary,
        index=False,
        encoding="utf-8-sig",
    )

    temporary.replace(DATA)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--reviewer", required=True)

    parser.add_argument(
        "--role",
        choices=["development", "test"],
        default="development",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=20,
    )

    args = parser.parse_args()

    if args.limit < 1:
        parser.error("--limit must be positive")

    df = pd.read_csv(
        DATA,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    assert df["id"].is_unique

    # Never load the model for blind test annotation.
    model = (
        load_model()
        if args.role == "development"
        else None
    )

    pending = df[
        (df["dataset_role"] == args.role)
        & (df["review_status"] == "pending")
    ].head(args.limit)

    print("TECHWATCH AI - V3 ANNOTATION")
    print("Reviewer:", args.reviewer)
    print("Role:", args.role)
    print("Model assistance:", model is not None)

    try:

        for index, article in pending.iterrows():

            print("\n" + "=" * 65)
            print("ID:", article["id"])
            print("TITLE:", article["title"])
            print("\nCONTENT:", article["content"])

            suggestion = None

            if model is not None:

                text = (
                    article["title"]
                    + "\n"
                    + article["content"]
                )

                probabilities = model.predict_proba([text])[0]

                best = probabilities.argmax()

                suggestion = str(model.classes_[best])

                print("\nML SUGGESTION:", suggestion)
                print(
                    "Model probability:",
                    f"{probabilities[best]:.2%}",
                )

            print("\nCATEGORIES:")

            for key, value in CATEGORIES.items():
                print(key + ".", value)

            if suggestion is not None:
                print("a. Accept ML suggestion")

            print("0. Defer article")
            print("q. Save and quit")

            while True:

                choice = input(
                    "\nChoose category: "
                ).strip().lower()

                if choice == "q":
                    return

                if choice == "0":

                    df.at[index, "review_status"] = "deferred"
                    save(df)
                    break

                if choice == "a" and suggestion is not None:

                    category = suggestion

                elif choice in CATEGORIES:

                    category = CATEGORIES[choice]

                else:

                    print("Invalid choice.")
                    continue

                print("Selected:", category)

                confirm = input(
                    "Confirm annotation? (y/n): "
                ).strip().lower()

                if confirm != "y":
                    continue

                df.at[index, "category"] = category

                df.at[index, "review_status"] = "validated"

                df.at[index, "reviewer"] = args.reviewer

                df.at[index, "label_origin"] = (
                    "human_assisted"
                    if model is not None
                    else "human_manual"
                )

                save(df)

                print("Annotation saved.")
                break

    except KeyboardInterrupt:

        print("\nSession interrupted safely.")

    finally:

        print("\nANNOTATION PROGRESS")

        print(pd.crosstab(
            df["dataset_role"],
            df["review_status"],
        ))

        print("Existing annotations preserved.")


if __name__ == "__main__":
    main()
