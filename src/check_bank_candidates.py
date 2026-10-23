import csv
from pathlib import Path

from split_dataset import get_domain_group


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"

CANDIDATES = {
    "Bandhan Bank": "bandhanbank.com",
    "CSB Bank": "csb.co.in",
    "City Union Bank": "cityunionbank.com",
    "DCB Bank": "dcbbank.com",
    "Dhanlaxmi Bank": "dhanbank.com",
    "Federal Bank": "federalbank.co.in",
    "Jammu and Kashmir Bank": "jkbank.com",
    "Karnataka Bank": "karnatakabank.com",
    "Karur Vysya Bank": "kvb.co.in",
    "Nainital Bank": "nainitalbank.co.in",
    "South Indian Bank": "southindianbank.com",
    "Tamilnad Mercantile Bank": "tmb.in",
}

SPLITS = (
    "train.csv",
    "validation.csv",
    "test.csv",
    "deepurlbench_train.csv",
    "deepurlbench_validation.csv",
    "deepurlbench_test.csv",
)


def main():
    groups = {
        bank: get_domain_group("https://" + domain)
        for bank, domain in CANDIDATES.items()
    }
    overlaps = {bank: [] for bank in CANDIDATES}

    for filename in SPLITS:
        with (DATA / filename).open(
            encoding="utf-8-sig", newline=""
        ) as file:
            reader = csv.DictReader(file)

            if "url" not in (reader.fieldnames or []):
                raise ValueError(f"URL column missing: {filename}")

            existing_domains = {
                get_domain_group(row["url"])
                for row in reader
            }

        for bank, group in groups.items():
            if group in existing_domains:
                overlaps[bank].append(filename)

        print("Checked:", filename)

    eligible_count = 0

    print("\nCANDIDATE DOMAIN RESULTS")

    for bank, domain in CANDIDATES.items():
        matched = overlaps[bank]
        print(f"\n{bank}: {domain}")

        if matched:
            print("OVERLAP:", ", ".join(matched))
        else:
            eligible_count += 1
            print("NO DOMAIN OVERLAP - further verification required")

    print("\nDomains without overlap:", eligible_count)
    print("No websites visited; no models evaluated.")
    print("Current URLs, redirects and bank aliases are not checked yet.")


if __name__ == "__main__":
    main()