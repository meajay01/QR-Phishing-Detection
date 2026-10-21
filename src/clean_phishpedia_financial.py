import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
INPUT = DATA / "phishpedia_financial_candidates.csv"
OUTPUT = DATA / "phishpedia_financial_unique.csv"
REPORT = ROOT / "reports/phishpedia_financial_cleaning.json"


def main():
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("Cleaning outputs already exist.")

    grouped = {}
    input_rows = 0

    with INPUT.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        required = {
            "url", "label", "brand", "sector", "observed_at",
            "family_id", "source", "source_member",
        }

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Required columns are missing.")

        for row in reader:
            input_rows += 1
            url = row["url"].strip()

            if not url or row["label"] != "0":
                raise ValueError(f"Invalid candidate row: {input_rows}")

            grouped.setdefault(url, []).append(row)

    if not grouped:
        raise ValueError("Candidate dataset is empty.")

    fields = [
        "url", "label", "record_count", "brands_json",
        "sectors_json", "family_ids_json", "observed_at_json",
        "sources_json", "source_members_json",
        "records_missing_family_id",
    ]

    multi_brand_urls = 0
    multi_family_urls = 0
    urls_without_family = 0
    urls_with_missing_family_records = 0
    brand_counts = Counter()

    temporary = OUTPUT.with_suffix(".csv.tmp")

    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()

        for url, records in grouped.items():
            def values(field):
                return sorted({
                    row[field] for row in records if row[field]
                })

            brands = values("brand")
            families = values("family_id")
            missing = sum(not row["family_id"] for row in records)

            brand_counts.update(brands)
            multi_brand_urls += int(len(brands) > 1)
            multi_family_urls += int(len(families) > 1)
            urls_without_family += int(not families)
            urls_with_missing_family_records += int(missing > 0)

            writer.writerow({
                "url": url,
                "label": 0,
                "record_count": len(records),
                "brands_json": json.dumps(brands),
                "sectors_json": json.dumps(values("sector")),
                "family_ids_json": json.dumps(families),
                "observed_at_json": json.dumps(values("observed_at")),
                "sources_json": json.dumps(values("source")),
                "source_members_json": json.dumps(values("source_member")),
                "records_missing_family_id": missing,
            })

    temporary.replace(OUTPUT)

    report = {
        "input_rows": input_rows,
        "unique_urls": len(grouped),
        "duplicate_rows_consolidated": input_rows - len(grouped),
        "unique_urls_by_brand_nonexclusive": dict(brand_counts),
        "urls_with_multiple_brands": multi_brand_urls,
        "urls_with_multiple_family_ids": multi_family_urls,
        "urls_without_any_family_id": urls_without_family,
        "urls_with_at_least_one_missing_family_record":
            urls_with_missing_family_records,
        "matching": "Exact URL after stripping surrounding whitespace",
        "metadata_policy": "Preserve distinct values as JSON arrays",
        "original_candidate_csv_preserved": True,
        "cross_dataset_overlap_checked": False,
        "scope": "Historical financial-brand phishing candidates only",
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