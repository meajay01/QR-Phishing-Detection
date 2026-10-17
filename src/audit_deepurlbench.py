from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

import numpy as np
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "datasets" / "raw" / "DeepURLBench-main"
SAMPLE_RATE = 0.01
SEED = 42


def main():
    files = sorted((DATA_DIR / "urls_without_dns").glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"No Parquet files in {DATA_DIR}")

    rng = np.random.default_rng(SEED)
    stats = {label: Counter() for label in ("benign", "phishing")}

    print("Auditing a reproducible 1% random row sample.", flush=True)

    for index, file_path in enumerate(files, start=1):
        parquet_file = pq.ParquetFile(file_path)

        for batch in parquet_file.iter_batches(
            batch_size=50000, columns=["url", "label"]
        ):
            selected = np.flatnonzero(
                rng.random(batch.num_rows) < SAMPLE_RATE
            )
            data = batch.take(selected).to_pydict()

            for url, label in zip(data["url"], data["label"]):
                if label not in stats:
                    continue

                counts = stats[label]
                counts["sampled"] += 1

                if not isinstance(url, str) or not url.strip():
                    counts["invalid"] += 1
                    continue

                url = url.strip()
                parse_value = (
                    url
                    if "://" in url or url.startswith("//")
                    else "//" + url
                )

                try:
                    parsed = urlsplit(parse_value)
                    host = parsed.hostname
                    if not host or any(char.isspace() for char in url):
                        raise ValueError("Invalid URL")

                    counts["valid"] += 1
                    counts["https"] += int(parsed.scheme.lower() == "https")
                    counts["www_prefix"] += int(host.lower().startswith("www."))
                    counts["empty_path"] += int(parsed.path == "")
                    counts["slash_only_path"] += int(parsed.path == "/")
                    counts["other_path"] += int(parsed.path not in ("", "/"))
                    counts["has_query"] += int(bool(parsed.query))
                except ValueError:
                    counts["invalid"] += 1

        if index % 10 == 0 or index == len(files):
            print(f"Processed {index}/{len(files)} files", flush=True)

    for label, counts in stats.items():
        print(f"\n{label.upper()}")
        print("Sampled rows:", counts["sampled"])
        print("Unusable URLs:", counts["invalid"])
        print("Parseable URLs:", counts["valid"])

        for feature in (
            "https",
            "www_prefix",
            "empty_path",
            "slash_only_path",
            "other_path",
            "has_query",
        ):
            percentage = (
                100 * counts[feature] / counts["valid"]
                if counts["valid"] else 0
            )
            print(f"{feature}: {percentage:.2f}%")


if __name__ == "__main__":
    main()