import csv
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from split_dataset import get_domain_group


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "datasets/processed/deepurlbench_train.csv"
OUTPUT = ROOT / "datasets/processed/financial_benign_candidates_review.csv"

# Broad discovery terms only. These do not establish legitimacy.
TERMS = (
    "bank", "banking", "banc", "creditunion",
    "payment", "payments", "finance", "financial",
    "paypal", "stripe", "razorpay", "paytm",
    "phonepe", "cashfree", "payoneer", "worldpay",
    "adyen", "chase",
)


def main():
    if OUTPUT.exists():
        raise FileExistsError(
            f"Output already exists; review it before rerunning: {OUTPUT}"
        )

    candidates = []
    domain_counts = Counter()
    benign_rows = 0
    parsing_errors = 0

    with INPUT.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        required = {"url", "label", "first_seen", "source"}

        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Required input columns are missing")

        for row_number, row in enumerate(reader, start=2):
            if row["label"] not in {"0", "1"}:
                raise ValueError(f"Invalid label at CSV row {row_number}")

            if row["label"] != "1":
                continue

            benign_rows += 1
            value = row["url"].strip()

            try:
                parse_value = (
                    value
                    if "://" in value or value.startswith("//")
                    else "//" + value
                )
                host = urlsplit(parse_value).hostname
                if not host:
                    raise ValueError("Missing hostname")

                domain = get_domain_group(value)
            except (ValueError, UnicodeError):
                parsing_errors += 1
                continue

            # Match hostname only, not URL paths or query parameters.
            matches = [term for term in TERMS if term in host.lower()]
            if not matches:
                continue

            candidates.append({
                "url": value,
                "source_label": row["label"],
                "domain_group": domain,
                "matched_terms": "|".join(matches),
                "first_seen": row["first_seen"],
                "source": row["source"],
                "source_split": "deepurlbench_train",
                "review_status": "unreviewed",
            })
            domain_counts[domain] += 1

    fields = [
        "url", "source_label", "domain_group", "matched_terms",
        "first_seen", "source", "source_split", "review_status",
    ]

    with OUTPUT.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(candidates)

    print("Benign-labelled training rows inspected:", benign_rows)
    print("URL parsing errors:", parsing_errors)
    print("Candidate rows:", len(candidates))
    print("Candidate domain groups:", len(domain_counts))

    print("\nTop 30 candidate domains by row count:")
    for domain, count in domain_counts.most_common(30):
        # Defang display so domains are not presented as clickable links.
        print(f"{domain.replace('.', '[.]')}: {count}")

    print("\nSaved:", OUTPUT)
    print("Candidates only; financial relevance and legitimacy unverified.")
    print("Training-source data; not an independent evaluation set.")
    print("No websites visited; no model trained or evaluated.")


if __name__ == "__main__":
    main()