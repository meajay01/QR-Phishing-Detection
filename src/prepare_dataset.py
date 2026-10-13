import csv
from collections import Counter
from pathlib import Path


project_root = Path(__file__).resolve().parents[1]

input_path = (
    project_root
    / "datasets/raw/PhiUSIIL_Phishing_URL_Dataset.csv"
)

output_path = project_root / "datasets/processed/phishing_urls.csv"

unique_urls = {}

with input_path.open(encoding="utf-8-sig", newline="") as file:
    reader = csv.DictReader(file)

    for row_number, row in enumerate(reader, start=2):
        url = (row.get("URL") or "").strip()
        label = (row.get("label") or "").strip()

        if not url or label not in ("0", "1"):
            raise ValueError(f"Invalid URL or label at row {row_number}")

        if url in unique_urls and unique_urls[url] != label:
            raise ValueError(f"Conflicting labels at row {row_number}")

        unique_urls[url] = label

output_path.parent.mkdir(parents=True, exist_ok=True)

with output_path.open("w", encoding="utf-8", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["url", "label"])
    writer.writerows(unique_urls.items())

counts = Counter(unique_urls.values())

print("Saved:", output_path)
print("Unique URLs:", len(unique_urls))
print("Legitimate (1):", counts["1"])
print("Phishing (0):", counts["0"])