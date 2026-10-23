import csv
import json
import time
from pathlib import Path

from predict_hybrid import HybridPredictor, file_hash
from split_dataset import get_domain_group


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
INPUT = DATA / "phishpedia_financial_disjoint.csv"
REPORT = ROOT / "reports/financial_phishing_recall_v1.json"

EXISTING_SPLITS = (
    "train.csv",
    "validation.csv",
    "test.csv",
    "deepurlbench_train.csv",
    "deepurlbench_validation.csv",
    "deepurlbench_test.csv",
)


def main():
    if REPORT.exists():
        raise FileExistsError(
            "Report already exists. Preserve it before rerunning."
        )

    with INPUT.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)

        if not {"url", "label"}.issubset(reader.fieldnames or []):
            raise ValueError("Required URL/label columns missing.")

        rows = list(reader)

    if len(rows) != 4561:
        raise ValueError(f"Expected 4561 rows; found {len(rows)}.")

    if any(row["label"] != "0" for row in rows):
        raise ValueError("Expected phishing-only source labels.")

    urls = [row["url"] for row in rows]

    if len(set(urls)) != len(urls):
        raise ValueError("Duplicate URLs found.")

    candidate_domains = {get_domain_group(url) for url in urls}

    print("Checking domain separation...")
    split_hashes = {}

    for filename in EXISTING_SPLITS:
        path = DATA / filename

        with path.open(encoding="utf-8-sig", newline="") as file:
            existing_domains = {
                get_domain_group(row["url"])
                for row in csv.DictReader(file)
            }

        overlap = candidate_domains & existing_domains
        print(f"{filename}: shared domains = {len(overlap)}")

        if overlap:
            raise ValueError("Domain overlap found; evaluation stopped.")

        split_hashes[filename] = file_hash(path)

    predictor = HybridPredictor()
    print("\nFrozen models verified. Starting offline inference...")

    detected = {
        "random_forest": 0,
        "character_cnn": 0,
        "hybrid": 0,
    }
    truncated = 0
    unknown_rows = 0
    unknown_characters = 0

    start = time.perf_counter()

    for index, url in enumerate(urls, start=1):
        try:
            result = predictor.predict(url)
        except (ValueError, RuntimeError) as error:
            raise RuntimeError(
                f"Inference failed at data row {index}; "
                "no final report saved."
            ) from error

        # Fixed rules; no threshold tuning on this collection.
        # At an exact tie, class 0 (phishing) wins.
        detected["random_forest"] += int(
            result["rf_phishing_score"] >= 0.5
        )
        detected["character_cnn"] += int(
            result["cnn_phishing_score"] >= 0.5
        )
        detected["hybrid"] += int(
            result["prediction"] == "phishing"
        )

        truncated += int(result["cnn_truncated"])
        count = result["cnn_unknown_characters"]
        unknown_rows += int(count > 0)
        unknown_characters += count

        if index % 100 == 0 or index == len(urls):
            print(f"Processed {index}/{len(urls)}")

    results = {}

    for name, count in detected.items():
        results[name] = {
            "phishing_detected": count,
            "phishing_missed": len(urls) - count,
            "phishing_recall": count / len(urls),
        }

    report = {
        "scope": "Historical financial-brand phishing-only evaluation",
        "source_labels": "Inherited from Phishpedia",
        "input_sha256": file_hash(INPUT),
        "rows": len(urls),
        "domain_groups": len(candidate_domains),
        "existing_split_sha256": split_hashes,
        "domain_overlap_with_existing_splits": 0,
        "cross_source_family_overlap_checked": False,
        "hybrid_config_sha256": file_hash(
            ROOT / "models/deepurlbench_hybrid_v1.json"
        ),
        "frozen_settings": predictor.config,
        "standalone_phishing_threshold": 0.5,
        "results": results,
        "cnn_truncated_rows": truncated,
        "cnn_rows_with_unknown_characters": unknown_rows,
        "cnn_unknown_characters_total": unknown_characters,
        "inference_seconds": time.perf_counter() - start,
        "limitations": [
            "No benign examples; false-positive rate is unavailable.",
            "Does not establish two-class payment detection performance.",
            "Historical financial-brand impersonation URLs; "
            "not necessarily payment pages.",
            "Domain separation does not establish campaign/family independence.",
            "This is not a UPI recipient fraud evaluation.",
            "Do not tune these models using these evaluation results.",
        ],
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)

    with REPORT.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)

    for name, metrics in results.items():
        print(f"\n{name.upper()}")
        print("Detected:", metrics["phishing_detected"])
        print("Missed:", metrics["phishing_missed"])
        print(f"Phishing recall: {metrics['phishing_recall']:.4f}")

    print("\nCNN truncated rows:", truncated)
    print("CNN rows with unknown characters:", unknown_rows)
    print("Saved report:", REPORT)
    print("No websites visited; no models retrained.")


if __name__ == "__main__":
    main()