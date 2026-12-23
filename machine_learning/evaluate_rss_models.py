"""Evaluate frozen TechWatch classifiers on a held-out RSS set.

Run from repository root:
python -m machine_learning.evaluate_rss_models --articles PATH --annotations PATH
Use --reference human only after filling human_category and human_reviewer.
No training, Gemini requests, database writes, or model updates.
"""
import argparse
import hashlib
from pathlib import Path

import pandas as pd
from sklearn.metrics import (
    accuracy_score, precision_recall_fscore_support,
    classification_report, confusion_matrix,
)

CATEGORIES = [
    "Intelligence artificielle", "Cybersecurite", "Cloud Computing",
    "Developpement logiciel", "Data Science", "DevOps",
    "Reseaux et IoT", "Autre",
]
ROOT = Path(__file__).resolve().parents[1]


def load_csv(path):
    return pd.read_csv(path, encoding="utf-8-sig",
                       keep_default_na=False, dtype=str)


def text_digest(title, content):
    def normalize(text):
        return text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(
        (normalize(title) + "\0" + normalize(content)).encode("utf-8")
    ).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def prepare(articles_path, annotations_path, dataset_path):
    articles = load_csv(articles_path)
    annotations = load_csv(annotations_path)
    source = load_csv(dataset_path)
    for frame in (articles, annotations, source):
        require(frame["id"].is_unique and frame["id"].str.strip().ne("").all(),
                "Duplicate or empty IDs")
    test = source.loc[source["dataset_role"].eq("test")]
    dev = source.loc[source["dataset_role"].eq("development")]
    require(len(articles) == len(annotations) == len(test) == 100,
            "Expected 100 reserved test records")
    require(set(articles["id"]) == set(annotations["id"]) == set(test["id"]),
            "IDs do not match reserved test set")
    require(set(articles["id"]).isdisjoint(dev["id"]),
            "Development/test ID overlap")
    require(annotations["label_origin"].eq("ai_blind_preannotation").all(),
            "Unexpected annotation origin")
    require(annotations["ai_suggested_category"].isin(CATEGORIES).all(),
            "Invalid AI reference category")
    require(annotations["ai_needs_review"].isin(["true", "false"]).all(),
            "Invalid review flag")
    merged = articles[["id", "title", "content"]].merge(
        annotations, on="id", validate="one_to_one")
    hashes = {r.id: text_digest(r.title, r.content)
              for r in test.itertuples(index=False)}
    for row in merged.itertuples(index=False):
        digest = text_digest(row.title, row.content)
        require(digest == row.text_sha256 == hashes[row.id],
                f"Article text changed for ID {row.id}")
    return merged


def evaluate(frame, reference, output):
    from backend.ai.local_classifier import LocalArticleClassifier

    output.mkdir(parents=True, exist_ok=True)
    y_true = frame["reference_category"].tolist()
    predictions = frame[["id", "reference_category", "ai_needs_review"]].copy()
    metrics = []
    for version in ("v1", "v2", "v3"):
        classifier = LocalArticleClassifier(version=version)
        classifier.load()
        categories = []
        probabilities = []
        for row in frame.itertuples(index=False):
            result = classifier.classify(row.title, row.content)
            category = result["category"]
            require(category in CATEGORIES, "Invalid model prediction")
            categories.append(category)
            probabilities.append(float(result["probability"]))
        predictions[f"{version}_category"] = categories
        predictions[f"{version}_probability"] = probabilities

        # Both the complete set and the non-ambiguous AI subset are reported.
        # No example is moved into training, excluded from the primary score,
        # or selected using the model predictions.
        subsets = {"all": [True] * len(frame)}
        if reference == "ai":
            subsets["not_flagged"] = frame["ai_needs_review"].eq("false").tolist()
        for subset, mask in subsets.items():
            truth = [v for v, keep in zip(y_true, mask) if keep]
            pred = [v for v, keep in zip(categories, mask) if keep]
            if not truth:
                continue
            precision, recall, f1, _ = precision_recall_fscore_support(
                truth, pred, labels=CATEGORIES, average="macro", zero_division=0
            )
            metrics.append({
                "reference": reference, "subset": subset, "model": version,
                "documents": len(truth), "accuracy": accuracy_score(truth, pred),
                "precision_macro": precision, "recall_macro": recall,
                "f1_macro": f1,
            })
            matrix = confusion_matrix(truth, pred, labels=CATEGORIES)
            pd.DataFrame(matrix, index=CATEGORIES, columns=CATEGORIES).rename_axis(
                "reference_category"
            ).to_csv(output / f"confusion_{version}_{subset}.csv",
                     encoding="utf-8-sig")
            report = classification_report(
                truth, pred, labels=CATEGORIES, target_names=CATEGORIES,
                output_dict=True, zero_division=0)
            pd.DataFrame(report).T.to_csv(
                output / f"report_{version}_{subset}.csv", encoding="utf-8-sig")
    metrics_df = pd.DataFrame(metrics)
    metrics_df.to_csv(output / "metrics.csv", index=False, encoding="utf-8-sig")
    predictions.to_csv(output / "predictions.csv", index=False, encoding="utf-8-sig")
    frame["reference_category"].value_counts().reindex(
        CATEGORIES, fill_value=0
    ).rename("support").to_csv(output / "reference_distribution.csv",
                                encoding="utf-8-sig")
    (output / "methodology.txt").write_text(
        "Reference: " + reference + "\n"
        + ("AI-generated provisional labels: agreement, not human-ground-truth accuracy.\n"
           if reference == "ai" else "Human-reviewed reference labels, supplied by reviewers.\n")
        + f"Documents: {len(frame)}\n"
        + "Eight fixed categories; macro averages include all eight.\n"
        + "Full-set scores are primary; unflagged subset is descriptive only.\n"
        + "The same assistant family supplied some training pseudo-labels.\n"
        + "No model fitting or threshold selection was performed by this script.\n",
        encoding="utf-8")
    print(metrics_df.round(4).to_string(index=False))
    print("Saved:", output)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--articles", required=True, type=Path)
    parser.add_argument("--annotations", required=True, type=Path)
    parser.add_argument("--dataset", type=Path, default=ROOT / "machine_learning/datasets/processed/rss_v3_preannotated.csv")
    parser.add_argument("--reference", choices=["ai", "human"], default="ai")
    args = parser.parse_args()
    frame = prepare(args.articles, args.annotations, args.dataset)
    if args.reference == "human":
        require(frame["human_category"].isin(CATEGORIES).all()
                and frame["human_reviewer"].str.strip().ne("").all(),
                "Human evaluation requires valid categories and named reviewers for all 100 articles")
        frame["reference_category"] = frame["human_category"]
    else:
        frame["reference_category"] = frame["ai_suggested_category"]
        print("WARNING: provisional AI reference; NOT human-validated ground truth.")
    print(frame["reference_category"].value_counts().to_string())
    evaluate(frame, args.reference,
             ROOT / "machine_learning/results" / f"rss_evaluation_{args.reference}")


if __name__ == "__main__":
    main()
