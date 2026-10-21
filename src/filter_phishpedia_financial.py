import csv
import json
from pathlib import Path

from split_dataset import get_domain_group

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
OUTPUT = DATA / "phishpedia_financial_disjoint.csv"
REPORT = ROOT / "reports/phishpedia_financial_filtering.json"


def main():
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("Filtering outputs already exist.")

    existing_domains = set()

    for prefix in ("", "deepurlbench_"):
        for split in ("train", "validation", "test"):
            path = DATA / f"{prefix}{split}.csv"

            with path.open(encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    existing_domains.add(get_domain_group(row["url"]))

    retained = []
    excluded = 0
    retained_domains = set()

    with (DATA / "phishpedia_financial_unique.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames

        if not fields or not {"url", "label"}.issubset(fields):
            raise ValueError("Required columns missing.")

        for row in reader:
            if row["label"] != "0":
                raise ValueError("Unexpected label.")

            domain = get_domain_group(row["url"])

            if domain in existing_domains:
                excluded += 1
            else:
                retained.append(row)
                retained_domains.add(domain)

    if not retained:
        raise ValueError("No candidates remain.")

    temporary = OUTPUT.with_suffix(".csv.tmp")

    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(retained)

    temporary.replace(OUTPUT)

    report = {
        "input_unique_urls": len(retained) + excluded,
        "excluded_urls_on_existing_domains": excluded,
        "retained_urls": len(retained),
        "retained_domains": len(retained_domains),
        "domain_overlap_with_existing_splits": len(
            retained_domains & existing_domains
        ),
        "metadata_preserved": True,
        "scope": "Historical financial-brand phishing candidates only",
        "benign_examples_included": False,
        "cross_source_family_overlap_checked": False,
        "model_evaluation_performed": False,
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print(json.dumps(report, indent=2))
    print("\nSaved:", OUTPUT)


if __name__ == "__main__":
    main()