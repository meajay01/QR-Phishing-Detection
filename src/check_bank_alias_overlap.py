import csv
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

from split_dataset import get_domain_group


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"

# Domains supported by the official sources checked so far.
# This is a known-alias list, not an exhaustive ownership inventory.
BANK_DOMAINS = {
    "CSB Bank": (
        "csb.co.in",
        "csb.bank.in",
    ),
    "City Union Bank": (
        "cityunionbank.com",
        "cityunionbank.bank.in",
        "cub.bank.in",
    ),
}

SPLITS = (
    "train.csv",
    "validation.csv",
    "test.csv",
    "deepurlbench_train.csv",
    "deepurlbench_validation.csv",
    "deepurlbench_test.csv",
)


def hostname(url):
    value = url.strip()
    if "://" not in value and not value.startswith("//"):
        value = "//" + value

    host = urlsplit(value).hostname
    if not host:
        raise ValueError("URL has no hostname")

    return host.lower().rstrip(".").encode("idna").decode("ascii")


def belongs_to(host, domain):
    # Boundary check prevents matching something like fakecsb.co.in.
    return host == domain or host.endswith("." + domain)


def main():
    totals = Counter()
    legacy_total = 0

    for filename in SPLITS:
        counts = Counter()
        legacy_count = 0

        with (DATA / filename).open(
            encoding="utf-8-sig", newline=""
        ) as file:
            reader = csv.DictReader(file)

            if "url" not in (reader.fieldnames or []):
                raise ValueError(f"URL column missing: {filename}")

            for row in reader:
                host = hostname(row["url"])

                for bank, domains in BANK_DOMAINS.items():
                    if any(belongs_to(host, domain) for domain in domains):
                        counts[bank] += 1

                if get_domain_group(row["url"]) == "bank.in":
                    legacy_count += 1

        print(f"\n{filename}")
        for bank in BANK_DOMAINS:
            print(f"{bank} known-alias matches: {counts[bank]}")
            totals[bank] += counts[bank]

        print("Existing rows grouped as bank.in:", legacy_count)
        legacy_total += legacy_count

    print("\nSUMMARY")
    for bank in BANK_DOMAINS:
        print(f"{bank}: {totals[bank]} known-alias matches")

    print("Existing bank.in-group rows:", legacy_total)
    print("Known aliases checked only; ownership inventory is not exhaustive.")
    print("No datasets modified; no websites visited; no models evaluated.")


if __name__ == "__main__":
    main()