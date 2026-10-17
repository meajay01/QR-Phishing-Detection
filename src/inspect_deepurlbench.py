from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "datasets" / "raw" / "DeepURLBench-main"


def inspect_folder(folder):
    files = sorted(folder.glob("*.parquet"))

    if not files:
        raise FileNotFoundError(f"No Parquet files found: {folder}")

    label_counts = Counter()
    total_rows = 0
    missing_urls = 0
    missing_labels = 0

    print(f"\nInspecting: {folder.name}", flush=True)
    print("Parquet files:", len(files))

    for index, file_path in enumerate(files, start=1):
        parquet_file = pq.ParquetFile(file_path)
        columns = parquet_file.schema_arrow.names

        if not {"url", "label"}.issubset(columns):
            raise ValueError(
                f"Required columns missing in: {file_path}"
            )

        for batch in parquet_file.iter_batches(
            batch_size=50000,
            columns=["url", "label"],
        ):
            data = batch.to_pydict()
            total_rows += batch.num_rows

            for url, label in zip(data["url"], data["label"]):
                if url is None or not url.strip():
                    missing_urls += 1

                if label is None or not label.strip():
                    missing_labels += 1
                else:
                    label_counts[label] += 1

        if index % 10 == 0 or index == len(files):
            print(
                f"Processed {index}/{len(files)} files",
                flush=True,
            )

    print("\nRESULT:", folder.name)
    print("Total rows:", total_rows)
    print("Label counts:", dict(sorted(label_counts.items())))
    print("Missing URLs:", missing_urls)
    print("Missing labels:", missing_labels)


def main():
    for folder_name in ("urls_without_dns", "urls_with_dns"):
        inspect_folder(DATA_DIR / folder_name)


if __name__ == "__main__":
    main()