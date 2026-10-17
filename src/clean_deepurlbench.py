import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "datasets/processed/deepurlbench_candidates.csv"
OUTPUT = ROOT / "datasets/processed/deepurlbench_clean.csv"
REPORT = ROOT / "reports/deepurlbench_cleaning.json"


def main():
    first_rows = {}
    labels_by_url = {}
    occurrences = Counter()
    total_rows = 0

    with INPUT.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {"url", "label", "first_seen", "source"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Required CSV columns are missing.")

        for row in reader:
            total_rows += 1
            url = row["url"].strip()
            label = row["label"]

            if not url or label not in {"0", "1"}:
                raise ValueError(f"Invalid data at CSV row {total_rows + 1}")

            row["url"] = url
            occurrences[url] += 1
            labels_by_url.setdefault(url, set()).add(label)
            first_rows.setdefault(url, row)

    conflicts = {
        url for url, labels in labels_by_url.items()
        if len(labels) > 1
    }

    clean_counts = Counter()
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".csv.tmp")

    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["url", "label", "first_seen", "source"],
        )
        writer.writeheader()

        for url, row in first_rows.items():
            if url in conflicts:
                continue
            writer.writerow(row)
            clean_counts[row["label"]] += 1

    temporary.replace(OUTPUT)

    report = {
        "scope": "Selected DeepURLBench candidate sample only",
        "matching": "Exact URL string after stripping surrounding whitespace",
        "input_rows": total_rows,
        "unique_url_strings": len(first_rows),
        "duplicate_rows_beyond_first": total_rows - len(first_rows),
        "conflicting_unique_urls": len(conflicts),
        "rows_with_conflicting_urls": sum(
            occurrences[url] for url in conflicts
        ),
        "clean_rows": sum(clean_counts.values()),
        "benign_1": clean_counts["1"],
        "phishing_0": clean_counts["0"],
        "conflict_policy": "Exclude every URL with conflicting labels",
        "duplicate_policy": "Keep first occurrence for consistent labels",
        "timestamp_policy": "Keep retained row timestamp; not necessarily earliest",
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("\nSaved dataset:", OUTPUT)
    print("Saved report:", REPORT)


if __name__ == "__main__":
    main()