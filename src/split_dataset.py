import csv
import ipaddress
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import tldextract



project_root = Path(__file__).resolve().parents[1]
data_folder = project_root / "datasets/processed"

extract_domain = tldextract.TLDExtract(
    suffix_list_urls=(),
    cache_dir=None,
    include_psl_private_domains=False,
)


def get_domain_group(url):
    # Add // only for parsing URLs that have no scheme.
    value = url if "://" in url or url.startswith("//") else "//" + url
    host = urlsplit(value).hostname

    if not host:
        raise ValueError("URL has no hostname")

    host = host.lower().rstrip(".")

    if not host or any(char.isspace() for char in host):
        raise ValueError("Hostname is empty or contains whitespace")

    # Keep URLs with the same IP address in one group.
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass

    # Normalize international domain names for consistent grouping.
    host = host.encode("idna").decode("ascii")
    parts = extract_domain(host)

    return parts.top_domain_under_public_suffix or host

def main():

    from sklearn.model_selection import GroupShuffleSplit
    with (data_folder / "phishing_urls.csv").open(
        encoding="utf-8", newline=""
    ) as file:
        reader = csv.DictReader(file)

        if not {"url", "label"}.issubset(reader.fieldnames or []):
            raise ValueError("Required columns url and label were not found")

        rows = list(reader)

    if not rows:
        raise ValueError("Dataset is empty")

    groups = []

    for row_number, row in enumerate(rows, start=2):
        if not row["url"] or row["label"] not in ("0", "1"):
            raise ValueError(f"Invalid data at CSV row {row_number}")

        try:
            groups.append(get_domain_group(row["url"]))
        except ValueError as error:
            raise ValueError(
                f"Cannot group CSV row {row_number}: {error}"
            ) from error

    # First: 70% training groups, 30% remaining groups.
    first_split = GroupShuffleSplit(
        n_splits=1,
        test_size=0.30,
        random_state=42,
    )

    train_indices, remaining_indices = next(
        first_split.split(rows, groups=groups)
    )

    remaining_rows = [rows[i] for i in remaining_indices]
    remaining_groups = [groups[i] for i in remaining_indices]

    # Second: divide the remaining groups equally.
    second_split = GroupShuffleSplit(
        n_splits=1,
        test_size=0.50,
        random_state=42,
    )

    val_local, test_local = next(
        second_split.split(remaining_rows, groups=remaining_groups)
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

    for left, right in (
        ("train", "validation"),
        ("train", "test"),
        ("validation", "test"),
    ):
        overlap = domain_sets[left] & domain_sets[right]
        print(f"{left} / {right} domain overlap:", len(overlap))

        if overlap:
            raise ValueError("Domain overlap found; split not saved")

    # Check both classes exist before saving any split.
    for name, indices in splits.items():
        labels = {rows[i]["label"] for i in indices}

        if labels != {"0", "1"}:
            raise ValueError(f"{name} does not contain both classes")

    for name, indices in splits.items():
        output_path = data_folder / f"{name}.csv"

        with output_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=["url", "label"])
            writer.writeheader()
            writer.writerows(
                {"url": rows[i]["url"], "label": rows[i]["label"]}
                for i in indices
            )

        counts = Counter(rows[i]["label"] for i in indices)

        print(f"\n{name.upper()}")
        print("Rows:", len(indices))
        print("Domains/groups:", len(domain_sets[name]))
        print("Legitimate (1):", counts["1"])
        print("Phishing (0):", counts["0"])

    print("\nSplit files saved successfully.")
if __name__ == "__main__":
    main()