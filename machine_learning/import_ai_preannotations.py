"""Merge AI proposals into a NEW dataset without changing human labels or test rows."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

CATEGORIES = {
    "Intelligence artificielle", "Cybersecurite", "Cloud Computing",
    "Developpement logiciel", "Data Science", "DevOps", "Reseaux et IoT", "Autre",
}
EXTRA = [
    "ai_suggested_category", "ai_annotation_origin",
    "ai_needs_review", "ai_review_reason", "ai_text_basis",
]
SOURCE = Path("machine_learning/datasets/processed/rss_v3_review.csv")


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader.fieldnames or []), list(reader)


def digest(title, content):
    def norm(value):
        return value.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(json.dumps(
        [norm(title), norm(content)], ensure_ascii=False, separators=(",", ":")
    ).encode("utf-8")).hexdigest()


def index_by_id(rows):
    result = {}
    for row in rows:
        key = row["id"]
        if not key or key in result:
            raise ValueError("Empty or duplicate ID")
        result[key] = row
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument("--dataset", type=Path, default=SOURCE)
    parser.add_argument("--output", type=Path,
                        default=SOURCE.with_name("rss_v3_preannotated.csv"))
    args = parser.parse_args()
    fields, dataset = read_csv(args.dataset)
    _, annotations = read_csv(args.annotations)
    if set(EXTRA) & set(fields):
        raise ValueError("Use the original dataset, not a previously merged file.")
    if args.output.exists():
        raise FileExistsError(f"Output already exists: {args.output}")
    if len(annotations) != 390:
        raise ValueError("Expected exactly 390 exported proposals.")
    base = index_by_id(dataset)
    proposals = index_by_id(annotations)
    for key, proposal in proposals.items():
        if key not in base:
            raise ValueError(f"Unknown ID: {key}")
        row = base[key]
        if row["dataset_role"] != "development" or row["review_status"] != "pending":
            raise ValueError(f"Not pending development: {key}")
        if digest(row["title"], row["content"]) != proposal["text_sha256"]:
            raise ValueError(f"Source text changed: {key}")
        if proposal["label_origin"] != "ai_preannotation":
            raise ValueError(f"Invalid label origin: {key}")
        if proposal["suggested_category"] not in CATEGORIES:
            raise ValueError(f"Invalid category: {key}")
        if proposal["needs_review"] not in {"true", "false"}:
            raise ValueError(f"Invalid review flag: {key}")
    for row in dataset:
        for field in EXTRA:
            row[field] = ""
        proposal = proposals.get(row["id"])
        if proposal is None:
            continue
        row.update(
            ai_suggested_category=proposal["suggested_category"],
            ai_annotation_origin=proposal["label_origin"],
            ai_needs_review=proposal["needs_review"],
            ai_review_reason=proposal["review_reason"],
            ai_text_basis=proposal["text_basis"],
        )
    # Exclusive creation: never overwrite the original or an earlier output.
    with args.output.open("x", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields + EXTRA)
        writer.writeheader()
        writer.writerows(dataset)
    print("Total rows:", len(dataset))
    print("AI proposals:", len(proposals))
    print("By review flag:", dict(Counter(p["needs_review"] for p in proposals.values())))
    print("Existing human annotations and test labels preserved.")
    print("Saved:", args.output)
    print("IMPORT COMPLETED")


if __name__ == "__main__":
    main()
