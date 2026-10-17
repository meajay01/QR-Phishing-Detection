import csv
from collections import Counter
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
INPUT_DIR = ROOT / "datasets/raw/DeepURLBench-main/urls_without_dns"
OUTPUT = ROOT / "datasets/processed/deepurlbench_candidates.csv"

SAMPLE_RATE = 0.01
SEED = 42
LABEL_MAP = {"benign": 1, "phishing": 0}


def main():
    files = sorted(INPUT_DIR.glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"No Parquet files in {INPUT_DIR}")

    if OUTPUT.exists():
        raise FileExistsError(
            f"Output already exists: {OUTPUT}. Check it before rerunning."
        )

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    temporary = OUTPUT.with_suffix(".csv.tmp")
    rng = np.random.default_rng(SEED)
    counts = Counter()

    with temporary.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["url", "label", "first_seen", "source"],
        )
        writer.writeheader()

        for index, file_path in enumerate(files, start=1):
            parquet_file = pq.ParquetFile(file_path)

            for batch in parquet_file.iter_batches(
                batch_size=50000,
                columns=["url", "label", "first_seen"],
            ):
                selected = np.flatnonzero(
                    rng.random(batch.num_rows) < SAMPLE_RATE
                )
                data = batch.take(selected).to_pydict()

                for url, label, first_seen in zip(
                    data["url"], data["label"], data["first_seen"]
                ):
                    if label not in LABEL_MAP:
                        continue

                    if not isinstance(url, str) or not url.strip():
                        raise ValueError(f"Missing URL in {file_path.name}")

                    writer.writerow({
                        "url": url.strip(),
                        "label": LABEL_MAP[label],
                        "first_seen": (
                            first_seen.isoformat()
                            if first_seen is not None else ""
                        ),
                        "source": "DeepURLBench/urls_without_dns",
                    })
                    counts[label] += 1

            if index % 10 == 0 or index == len(files):
                print(
                    f"Processed {index}/{len(files)} files",
                    flush=True,
                )

    temporary.replace(OUTPUT)

    print("\nSaved:", OUTPUT)
    print("Benign (1):", counts["benign"])
    print("Phishing (0):", counts["phishing"])
    print("Total candidate rows:", sum(counts.values()))
    print("Duplicates and label conflicts: not checked yet")


if __name__ == "__main__":
    main()