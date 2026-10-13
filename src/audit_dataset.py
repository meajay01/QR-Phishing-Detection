import csv
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from urllib.parse import urlsplit


project_root = Path(__file__).resolve().parents[1]
input_path = project_root / "datasets/processed/train.csv"

counts = defaultdict(Counter)
lengths = defaultdict(list)

with input_path.open(encoding="utf-8", newline="") as file:
    reader = csv.DictReader(file)

    for row in reader:
        url = row["url"].strip()
        label = row["label"]

        value = (
            url
            if "://" in url or url.startswith("//")
            else "//" + url
        )

        parsed = urlsplit(value)
        host = parsed.hostname or ""

        counts[label]["total"] += 1
        counts[label]["https"] += int(parsed.scheme == "https")
        counts[label]["www_prefix"] += int(host.startswith("www."))
        counts[label]["empty_path"] += int(parsed.path == "")
        counts[label]["slash_only_path"] += int(parsed.path == "/")
        counts[label]["other_path"] += int(
            parsed.path not in ("", "/")
        )
        counts[label]["has_query"] += int(bool(parsed.query))

        lengths[label].append(len(url))

for label, name in (("0", "PHISHING"), ("1", "LEGITIMATE")):
    total = counts[label]["total"]

    print(f"\n{name}: {total} training URLs")

    for feature in (
        "https",
        "www_prefix",
        "empty_path",
        "slash_only_path",
        "other_path",
        "has_query",
    ):
        percentage = 100 * counts[label][feature] / total
        print(f"{feature}: {percentage:.2f}%")

    print("Median URL length:", median(lengths[label]))