import csv
import json
from collections import Counter
from pathlib import Path

from split_dataset import get_domain_group

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
REPORT = ROOT / "reports/deepurlbench_domain_overlap.json"


def read_domain_counts(path):
    counts = Counter()

    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)

        if "url" not in (reader.fieldnames or []):
            raise ValueError(f"URL column missing: {path.name}")

        for row_number, row in enumerate(reader, start=2):
            try:
                group = get_domain_group(row["url"])
            except (ValueError, UnicodeError) as error:
                raise ValueError(
                    f"{path.name}, row {row_number}: {error}"
                ) from error

            counts[group] += 1

    return counts


def main():
    existing = {}

    for name in ("train", "validation", "test"):
        existing[name] = set(read_domain_counts(DATA / f"{name}.csv"))
        print(f"Loaded existing {name} domains:", len(existing[name]))

    for left, right in (
        ("train", "validation"),
        ("train", "test"),
        ("validation", "test"),
    ):
        if existing[left] & existing[right]:
            raise ValueError(f"Existing {left}/{right} domains overlap.")

    candidates = read_domain_counts(DATA / "deepurlbench_clean.csv")
    candidate_domains = set(candidates)

    report = {
        "scope": "Domain overlap only; no model evaluation",
        "candidate_rows": sum(candidates.values()),
        "candidate_domains": len(candidate_domains),
        "overlap_with_phiusiil": {},
    }

    for name, domains in existing.items():
        overlap = candidate_domains & domains
        report["overlap_with_phiusiil"][name] = {
            "shared_domains": len(overlap),
            "deepurlbench_rows_on_shared_domains": sum(
                candidates[domain] for domain in overlap
            ),
        }

    reserved = existing["validation"] | existing["test"]
    blocked = candidate_domains & reserved

    report["rows_on_existing_validation_or_test_domains"] = sum(
        candidates[domain] for domain in blocked
    )

    all_existing = set().union(*existing.values())
    new_domains = candidate_domains - all_existing

    report["domains_absent_from_all_existing_splits"] = len(new_domains)
    report["rows_on_those_new_domains"] = sum(
        candidates[domain] for domain in new_domains
    )

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\n" + json.dumps(report, indent=2))
    print("\nSaved report:", REPORT)


if __name__ == "__main__":
    main()