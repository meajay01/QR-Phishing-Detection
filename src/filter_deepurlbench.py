import csv
import json
from collections import Counter
from pathlib import Path

from split_dataset import get_domain_group

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
OUTPUT = DATA / "deepurlbench_disjoint.csv"
REPORT = ROOT / "reports/deepurlbench_filtering.json"


def main():
    if OUTPUT.exists():
        raise FileExistsError(f"Output already exists: {OUTPUT}")

    existing_domains = set()

    for name in ("train", "validation", "test"):
        with (DATA / f"{name}.csv").open(
            encoding="utf-8", newline=""
        ) as handle:
            for row in csv.DictReader(handle):
                existing_domains.add(get_domain_group(row["url"]))

    counts = Counter()
    retained_domains = set()
    temporary = OUTPUT.with_suffix(".csv.tmp")

    with (DATA / "deepurlbench_clean.csv").open(
        encoding="utf-8", newline=""
    ) as source, temporary.open(
        "w", encoding="utf-8", newline=""
    ) as destination:
        reader = csv.DictReader(source)
        fields = ["url", "label", "first_seen", "source"]

        if not set(fields).issubset(reader.fieldnames or []):
            raise ValueError("Required columns are missing.")

        writer = csv.DictWriter(destination, fieldnames=fields)
        writer.writeheader()

        for row in reader:
            if row["label"] not in ("0", "1"):
                raise ValueError("Unexpected label")

            counts["input"] += 1
            group = get_domain_group(row["url"])

            if group in existing_domains:
                counts["excluded"] += 1
                continue

            writer.writerow({field: row[field] for field in fields})
            counts[row["label"]] += 1
            retained_domains.add(group)

    retained = counts["0"] + counts["1"]

    if not counts["0"] or not counts["1"]:
        raise ValueError("Both classes must remain.")

    if retained + counts["excluded"] != counts["input"]:
        raise ValueError("Row count mismatch.")

    temporary.replace(OUTPUT)

    report = {
        "input_rows": counts["input"],
        "excluded_rows_on_existing_phiusiil_domains": counts["excluded"],
        "retained_rows": retained,
        "retained_domains": len(retained_domains),
        "benign_1": counts["1"],
        "phishing_0": counts["0"],
        "domain_overlap_with_existing_phiusiil_splits": len(
            retained_domains & existing_domains
        ),
        "policy": "Exclude domains present in any existing PhiUSIIL split",
        "grouping": "Reuse split_dataset.get_domain_group",
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("\nSaved:", OUTPUT)
    print("Saved report:", REPORT)


if __name__ == "__main__":
    main()