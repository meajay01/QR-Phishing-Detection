import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRAIN_PATH = ROOT / "datasets/processed/deepurlbench_train.csv"
CONFIG_PATH = ROOT / "models/deepurlbench_char_encoder_v1.json"
REPORT_PATH = ROOT / "reports/deepurlbench_char_encoder_v1.json"

MAX_LENGTH = 256


def main():
    with TRAIN_PATH.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)

        if "url" not in (reader.fieldnames or []):
            raise ValueError("URL column missing.")

        urls = [row["url"] for row in reader]

    if not urls or any(not url for url in urls):
        raise ValueError("Empty dataset or empty URL found.")

    characters = sorted({char for url in urls for char in url})
    char_to_id = {
        char: index + 2
        for index, char in enumerate(characters)
    }

    config = {
        "max_length": MAX_LENGTH,
        "pad_id": 0,
        "unk_id": 1,
        "vocab_size": len(char_to_id) + 2,
        "char_to_id": char_to_id,
        "truncation": "Keep first max_length characters",
        "padding": "Right padding",
        "preserve_case": True,
        "vocabulary_source": TRAIN_PATH.name,
        "training_file_sha256": hashlib.sha256(
            TRAIN_PATH.read_bytes()
        ).hexdigest(),
    }

    truncated = sum(len(url) > MAX_LENGTH for url in urls)

    report = {
        **config,
        "training_rows": len(urls),
        "unique_training_characters": len(characters),
        "truncated_training_urls": truncated,
        "truncated_training_percent": 100 * truncated / len(urls),
        "validation_or_test_used_to_build_vocabulary": False,
    }

    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)

    CONFIG_PATH.write_text(
        json.dumps(config, indent=2) + "\n",
        encoding="utf-8",
    )
    REPORT_PATH.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("Training URLs:", len(urls))
    print("Unique characters:", len(characters))
    print("Vocabulary size including PAD/UNK:", config["vocab_size"])
    print("Maximum input length:", MAX_LENGTH)
    print("Truncated training URLs:", truncated)
    print("Saved encoder config:", CONFIG_PATH)
    print("Saved report:", REPORT_PATH)


if __name__ == "__main__":
    main()