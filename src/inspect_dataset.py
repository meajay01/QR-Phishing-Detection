import csv
from collections import Counter
from pathlib import Path


project_root = Path(__file__).resolve().parents[1]
file_path = (
    project_root
    / "datasets"
    / "raw"
    / "PhiUSIIL_Phishing_URL_Dataset.csv"
)

total_rows = 0
missing_urls = 0
duplicate_urls = 0
label_counts = Counter()
url_labels = {}

with file_path.open(encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    print("Columns:", reader.fieldnames)

    if not {"URL", "label"}.issubset(reader.fieldnames or []):
        raise ValueError("Required columns URL and label were not found")

    for row in reader:
        total_rows += 1
        url = (row.get("URL") or "").strip()
        label = (row.get("label") or "").strip()

        label_counts[label] += 1

        if not url:
            missing_urls += 1
            continue

        if url in url_labels:
            duplicate_urls += 1

        url_labels.setdefault(url, set()).add(label)

conflicting_urls = sum(
    len(labels) > 1 for labels in url_labels.values()
)

print("\nTotal rows:", total_rows)
print("Label counts:", dict(label_counts))
print("Missing URLs:", missing_urls)
print("Duplicate URLs:", duplicate_urls)
print("URLs with conflicting labels:", conflicting_urls)
print("Unexpected labels:", [
    label for label in label_counts if label not in ("0", "1")
])