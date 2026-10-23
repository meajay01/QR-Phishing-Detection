import csv
import json
from pathlib import Path

from predict_hybrid import HybridPredictor, file_hash


ROOT = Path(__file__).resolve().parents[1]
INPUT = ROOT / "datasets/processed/official_banking_pilot_v1.csv"
REPORT = ROOT / "reports/official_banking_pilot_v1.json"


def main():
    if REPORT.exists():
        raise FileExistsError("Report already exists; do not overwrite it.")

    with INPUT.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file))

    if len(rows) != 2 or any(row["label"] != "1" for row in rows):
        raise ValueError("Expected the two benign-labelled pilot URLs.")

    if len({row["url"] for row in rows}) != len(rows):
        raise ValueError("Duplicate URLs found.")

    predictor = HybridPredictor()
    results = []
    false_alarms = {
        "random_forest": 0,
        "character_cnn": 0,
        "hybrid": 0,
    }

    for row in rows:
        prediction = predictor.predict(row["url"])

        scores = {
            "random_forest": prediction["rf_phishing_score"],
            "character_cnn": prediction["cnn_phishing_score"],
            "hybrid": prediction["hybrid_phishing_score"],
        }

        print(f"\n{row['organization']}")
        decisions = {}

        for model, score in scores.items():
            threshold = (
                predictor.config["phishing_threshold"]
                if model == "hybrid"
                else 0.5
            )
            flagged = score >= threshold
            decisions[model] = "phishing" if flagged else "benign"
            false_alarms[model] += int(flagged)

            print(
                f"{model}: {decisions[model].upper()} "
                f"| phishing score: {score:.4f}"
            )

        print("CNN truncated:", prediction["cnn_truncated"])
        print("CNN unknown characters:", prediction["cnn_unknown_characters"])

        results.append({
            "source_record": row,
            "predictions": decisions,
            "scores": scores,
            "cnn_truncated": prediction["cnn_truncated"],
            "cnn_unknown_characters": prediction["cnn_unknown_characters"],
        })

    report = {
        "scope": "Two-organization benign banking pilot",
        "input_sha256": file_hash(INPUT),
        "rows": len(rows),
        "hybrid_config_sha256": file_hash(
            ROOT / "models/deepurlbench_hybrid_v1.json"
        ),
        "frozen_settings": predictor.config,
        "standalone_phishing_threshold": 0.5,
        "false_alarm_counts": false_alarms,
        "results": results,
        "limitations": [
            "Only two manually selected URLs; not a representative benchmark.",
            "Benign labels are based on official banking-link evidence.",
            "Known-alias overlap was checked separately; aliases are not exhaustive.",
            "No authenticated banking flow or recipient legitimacy was assessed.",
            "No model retraining or threshold tuning performed.",
            "Do not combine this pilot with the historical phishing set "
            "to claim representative overall accuracy.",
        ],
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)

    with REPORT.open("x", encoding="utf-8") as file:
        json.dump(report, file, indent=2)

    print("\nFALSE ALARMS ON THIS PILOT")
    for model, count in false_alarms.items():
        print(f"{model}: {count}/{len(rows)}")

    print("\nSaved:", REPORT)
    print("Offline inference only; no websites visited.")


if __name__ == "__main__":
    main()