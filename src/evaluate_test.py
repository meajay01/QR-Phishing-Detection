import csv
import hashlib
import json
import os
from pathlib import Path

import joblib
import numpy as np
import sklearn
import torch
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
)
from torch.utils.data import DataLoader, TensorDataset

from url_cnn import URLCharCNN, encode_url
from url_features import extract_url_features

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
MODELS = ROOT / "models"
REPORT_PATH = ROOT / "reports/deepurlbench_test_v1.json"
CONFIG_PATH = MODELS / "deepurlbench_test_manifest_v1.json"

RF_WEIGHT = 0.5
THRESHOLD = 0.5


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summarize(labels, predictions):
    return {
        "accuracy": float(accuracy_score(labels, predictions)),
        "balanced_accuracy": float(
            balanced_accuracy_score(labels, predictions)
        ),
        "classification_report": classification_report(
            labels,
            predictions,
            labels=[0, 1],
            target_names=["Phishing", "Benign"],
            output_dict=True,
            zero_division=0,
        ),
        "confusion_matrix_label_order": [0, 1],
        "confusion_matrix": confusion_matrix(
            labels, predictions, labels=[0, 1]
        ).tolist(),
    }


def main():
    if REPORT_PATH.exists() or CONFIG_PATH.exists():
        raise FileExistsError("Hybrid v1 outputs already exist.")

    torch.set_num_threads(min(4, os.cpu_count() or 1))

    rf_path = MODELS / "deepurlbench_random_forest_v1.joblib"
    cnn_path = MODELS / "deepurlbench_char_cnn_v1.pt"
    test_path = DATA / "deepurlbench_test.csv"

    # Load only this project's locally created model files.

    frozen_path = MODELS / "deepurlbench_hybrid_v1.json"
    frozen = json.loads(frozen_path.read_text(encoding="utf-8"))

    checks = {
        "rf_weight": RF_WEIGHT,
        "cnn_weight": 1 - RF_WEIGHT,
        "phishing_threshold": THRESHOLD,
        "rf_model": rf_path.name,
        "cnn_model": cnn_path.name,
        "rf_model_sha256": sha256(rf_path),
        "cnn_model_sha256": sha256(cnn_path),
    }

    for key, expected in checks.items():
        if frozen.get(key) != expected:
            raise ValueError(f"Frozen configuration mismatch: {key}")

    print("Frozen model hashes and hybrid settings verified.", flush=True)

    bundle = joblib.load(rf_path)
    if bundle["sklearn_version"] != sklearn.__version__:
        raise ValueError("Random Forest sklearn version mismatch.")

    rf = bundle["model"]
    feature_names = bundle["feature_names"]

    checkpoint = torch.load(
        cnn_path, map_location="cpu", weights_only=True
    )
    if checkpoint["label_mapping"] != {0: "phishing", 1: "benign"}:
        raise ValueError("Unexpected CNN label mapping.")

    encoder = checkpoint["encoder_config"]
    cnn = URLCharCNN(encoder["vocab_size"], encoder["pad_id"])
    cnn.load_state_dict(checkpoint["model_state_dict"])
    cnn.eval()

    with test_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    if not rows or any(row["label"] not in ("0", "1") for row in rows):
        raise ValueError("Empty test data or invalid labels.")

    labels = np.array([int(row["label"]) for row in rows])
    feature_rows = []

    # Both models receive the same URLs in the same order.
    for row in rows:
        features = extract_url_features(row["url"])
        if set(features) != set(feature_names):
            raise ValueError("Feature schema mismatch.")
        feature_rows.append([features[name] for name in feature_names])

    X = np.array(feature_rows, dtype=np.float32)
    if not np.isfinite(X).all():
        raise ValueError("Non-finite URL features.")

    classes = list(rf.classes_)
    if set(classes) != {0, 1}:
        raise ValueError("Unexpected RF classes.")

    rf_scores = rf.predict_proba(X)[:, classes.index(0)]
    rf_predictions = rf.predict(X)

    tokens = torch.tensor(
        [encode_url(row["url"], encoder) for row in rows],
        dtype=torch.long,
    )
    loader = DataLoader(
        TensorDataset(tokens),
        batch_size=256,
        shuffle=False,
        num_workers=0,
    )

    cnn_scores, cnn_predictions = [], []
    print("Running CNN test inference...", flush=True)

    with torch.no_grad():
        for (batch,) in loader:
            logits = cnn(batch)
            cnn_scores.extend(torch.softmax(logits, dim=1)[:, 0].tolist())
            cnn_predictions.extend(logits.argmax(dim=1).tolist())

    cnn_scores = np.array(cnn_scores)
    if not np.isfinite(rf_scores).all() or not np.isfinite(cnn_scores).all():
        raise ValueError("Non-finite model scores.")

    hybrid_scores = RF_WEIGHT * rf_scores + (1 - RF_WEIGHT) * cnn_scores
    hybrid_predictions = np.where(hybrid_scores >= THRESHOLD, 0, 1)

    comparison = {
        "random_forest": summarize(labels, rf_predictions),
        "character_cnn": summarize(labels, cnn_predictions),
        "hybrid": summarize(labels, hybrid_predictions),
    }

    config = {
        "method": "Weighted average of phishing scores",
        "rf_weight": RF_WEIGHT,
        "cnn_weight": 1 - RF_WEIGHT,
        "phishing_threshold": THRESHOLD,
        "decision_rule": "score >= threshold means phishing (0)",
        "rf_model": rf_path.name,
        "cnn_model": cnn_path.name,
        "rf_model_sha256": sha256(rf_path),
        "cnn_model_sha256": sha256(cnn_path),
        "weights_and_threshold": "Frozen from validation-stage hybrid v1",
        "scores_calibrated": False,
    }

    report = {
        "evaluation_split": "test",
        "test_rows": len(rows),
        "test_file_sha256": sha256(test_path),
        "hybrid_configuration": config,
        "comparison": comparison,
        "test_evaluated": True,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    CONFIG_PATH.write_text(
        json.dumps(config, indent=2) + "\n", encoding="utf-8"
    )
    REPORT_PATH.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )

    for name, metrics in comparison.items():
        phishing = metrics["classification_report"]["Phishing"]
        print(f"\n{name.upper()}")
        print(f"Accuracy: {metrics['accuracy']:.4f}")
        print(f"Balanced accuracy: {metrics['balanced_accuracy']:.4f}")
        print(f"Phishing precision: {phishing['precision']:.4f}")
        print(f"Phishing recall: {phishing['recall']:.4f}")
        print(f"Phishing F1: {phishing['f1-score']:.4f}")
        print("Confusion matrix [Phishing, Benign]:")
        print(np.array(metrics["confusion_matrix"]))

    print("\nSaved configuration:", CONFIG_PATH)
    print("Saved report:", REPORT_PATH)


if __name__ == "__main__":
    main()