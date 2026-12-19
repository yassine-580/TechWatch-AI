import argparse
from pathlib import Path
import pandas as pd

PATH = Path(
    "machine_learning/datasets/processed/rss_unified_review.csv"
)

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


def save(df):

    temporary = PATH.with_suffix(".tmp")

    df.to_csv(
        temporary,
        index=False,
        encoding="utf-8-sig",
    )

    temporary.replace(PATH)


def show_progress(df):

    validated = df[
        df["review_status"] == "validated"
    ]

    print("\nANNOTATION PROGRESS")

    print("Total:", len(df))
    print("Validated:", len(validated))

    print(
        "Remaining:",
        len(df) - len(validated)
    )

    print(
        "Progress:",
        f"{len(validated) / len(df):.2%}"
    )

    print("\nValidated categories:")

    print(
        validated["category"]
        .value_counts()
        .reindex(
            CATEGORIES.values(),
            fill_value=0,
        )
    )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--reviewer",
        required=True,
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
        PATH,
        encoding="utf-8-sig",
        keep_default_na=False,
        dtype=str,
    )

    assert df["id"].is_unique

    print("=" * 65)
    print("TECHWATCH AI - HUMAN RSS ANNOTATION")
    print("=" * 65)

    print("Reviewer:", args.reviewer)

    show_progress(df)

    pending = df[
        df["review_status"] != "validated"
    ]

    completed = 0
    skipped = 0
    visited = 0

    for index, article in pending.iterrows():

        if visited >= args.limit:
            break

        visited += 1

        print("\n" + "=" * 65)

        print("SESSION ARTICLE:", visited)
        print("ID:", article["id"])

        print("\nTITLE:")
        print(article["title"])

        print("\nCONTENT:")

        if article["content"].strip():
            print(article["content"])
        else:
            print("[No description available]")

        print("\nCATEGORIES:")

        for number, category in CATEGORIES.items():
            print(number + ".", category)

        print("0. Skip / insufficient context")
        print("q. Save and quit")

        while True:

            choice = input(
                "\nChoose category: "
            ).strip().lower()

            if choice == "q":

                save(df)
                show_progress(df)

                print("\nSESSION SAVED")
                return

            if choice == "0":

                df.at[index, "review_status"] = (
                    "deferred"
                )

                skipped += 1

                save(df)

                print("Article deferred.")
                break

            if choice not in CATEGORIES:

                print(
                    "Invalid choice. "
                    "Enter 1-8, 0 or q."
                )
                continue

            category = CATEGORIES[choice]

            print("\nSelected:", category)

            confirm = input(
                "Confirm annotation? (y/n): "
            ).strip().lower()

            if confirm != "y":
                print("Choose again.")
                continue

            df.at[index, "category"] = category

            df.at[index, "review_status"] = (
                "validated"
            )

            df.at[index, "reviewer"] = (
                args.reviewer
            )

            df.at[index, "label_origin"] = (
                "human_manual"
            )

            save(df)

            completed += 1

            print("Annotation saved.")
            break

    print("\nSession completed.")

    print("Validated this session:", completed)
    print("Skipped this session:", skipped)

    show_progress(df)

    print("\nANNOTATION SESSION COMPLETED")


if __name__ == "__main__":
    main()
