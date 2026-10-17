import csv
from collections import Counter
from pathlib import Path

from url_features import extract_url_features


project_root = Path(__file__).resolve().parents[1]
data_folder = project_root / "datasets/processed"

feature_names = list(extract_url_features("https://example.com"))

if len(feature_names) != 14:
    raise ValueError("Expected 14 URL features")

expected_rows = {
    "train": 113069,
    "validation": 19693,
    "test": 36754,
}

for split_name, expected_count in expected_rows.items():
    input_path = data_folder / f"deepurlbench_{split_name}.csv"
    output_path = data_folder / f"deepurlbench_{split_name}_features.csv"
    temporary_path = output_path.with_suffix(".tmp")

    row_count = 0
    label_counts = Counter()

    try:
        with (
            input_path.open(encoding="utf-8", newline="") as source,
            temporary_path.open(
                "w", encoding="utf-8", newline=""
            ) as destination,
        ):
            reader = csv.DictReader(source)

            if not {"url", "label"}.issubset(reader.fieldnames or []):
                raise ValueError("Required columns url and label not found")

            writer = csv.DictWriter(
                destination,
                fieldnames=feature_names + ["label"],
            )
            writer.writeheader()

            for line_number, row in enumerate(reader, start=2):
                if row["label"] not in ("0", "1"):
                    raise ValueError(
                        f"{split_name}: invalid label at line {line_number}"
                    )

                try:
                    features = extract_url_features(row["url"])
                except ValueError as error:
                    raise ValueError(
                        f"{split_name}: URL error at line "
                        f"{line_number}: {error}"
                    ) from error

                features["label"] = row["label"]
                writer.writerow(features)

                row_count += 1
                label_counts[row["label"]] += 1

        if row_count != expected_count:
            raise ValueError(
                f"{split_name}: expected {expected_count} rows, "
                f"found {row_count}"
            )

        temporary_path.replace(output_path)

    except Exception:
        temporary_path.unlink(missing_ok=True)
        raise

    print(f"\n{split_name.upper()}")
    print("Rows:", row_count)
    print("Features:", len(feature_names))
    print("Benign (1):", label_counts["1"])
    print("Phishing (0):", label_counts["0"])
    print("Saved:", output_path.name)