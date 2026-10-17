import csv
import json
from collections import Counter
from pathlib import Path

from sklearn.model_selection import GroupShuffleSplit

from split_dataset import get_domain_group

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
INPUT = DATA / "deepurlbench_disjoint.csv"
REPORT = ROOT / "reports/deepurlbench_splits.json"
SEED = 42


def main():
    outputs = {
        name: DATA / f"deepurlbench_{name}.csv"
        for name in ("train", "validation", "test")
    }

    for path in outputs.values():
        if path.exists():
            raise FileExistsError(f"Output already exists: {path}")

    with INPUT.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = ["url", "label", "first_seen", "source"]

        if not set(fields).issubset(reader.fieldnames or []):
            raise ValueError("Required columns are missing.")

        rows = list(reader)

    if not rows:
        raise ValueError("Dataset is empty.")

    groups = []
    seen_urls = set()

    for row in rows:
        if not row["url"] or row["label"] not in ("0", "1"):
            raise ValueError("Invalid URL or label.")

        if row["url"] in seen_urls:
            raise ValueError("Duplicate URL found.")

        seen_urls.add(row["url"])
        groups.append(get_domain_group(row["url"]))

    first = GroupShuffleSplit(
        n_splits=1, test_size=0.30, random_state=SEED
    )
    train_indices, remaining_indices = next(
        first.split(rows, groups=groups)
    )

    remaining_rows = [rows[i] for i in remaining_indices]
    remaining_groups = [groups[i] for i in remaining_indices]

    second = GroupShuffleSplit(
        n_splits=1, test_size=0.50, random_state=SEED
    )
    val_local, test_local = next(
        second.split(remaining_rows, groups=remaining_groups)
    )

    splits = {
        "train": train_indices,
        "validation": remaining_indices[val_local],
        "test": remaining_indices[test_local],
    }

    domain_sets = {
        name: {groups[i] for i in indices}
        for name, indices in splits.items()
    }

    overlaps = {}
    for left, right in (
        ("train", "validation"),
        ("train", "test"),
        ("validation", "test"),
    ):
        count = len(domain_sets[left] & domain_sets[right])
        overlaps[f"{left}/{right}"] = count
        print(f"{left} / {right} domain overlap: {count}")

        if count:
            raise ValueError("Domain overlap found.")

    # Validate every split before writing files.
    summary = {}
    for name, indices in splits.items():
        counts = Counter(rows[i]["label"] for i in indices)

        if set(counts) != {"0", "1"}:
            raise ValueError(f"{name} does not contain both classes.")

        summary[name] = {
            "rows": len(indices),
            "domains": len(domain_sets[name]),
            "benign_1": counts["1"],
            "phishing_0": counts["0"],
        }

    if sum(item["rows"] for item in summary.values()) != len(rows):
        raise ValueError("Split row count mismatch.")

    for name, indices in splits.items():
        temporary = outputs[name].with_suffix(".csv.tmp")

        with temporary.open(
            "w", encoding="utf-8", newline=""
        ) as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(
                {field: rows[i][field] for field in fields}
                for i in indices
            )

        temporary.replace(outputs[name])

        print(f"\n{name.upper()}")
        for key, value in summary[name].items():
            print(f"{key}: {value}")

    report = {
        "input": INPUT.name,
        "seed": SEED,
        "split_method": "Two-stage GroupShuffleSplit",
        "target_domain_group_ratios": [0.70, 0.15, 0.15],
        "grouping": "split_dataset.get_domain_group",
        "domain_overlaps": overlaps,
        "splits": summary,
        "test_model_evaluation_performed": False,
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )
    print("\nSplit files saved successfully.")
    print("Saved report:", REPORT)


if __name__ == "__main__":
    main()