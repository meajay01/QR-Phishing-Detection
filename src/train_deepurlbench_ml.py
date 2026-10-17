import csv
import json
import time
from pathlib import Path

import joblib
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
)

from url_features import extract_url_features


project_root = Path(__file__).resolve().parents[1]
data_folder = project_root / "datasets/processed"
model_folder = project_root / "models"
report_folder = project_root / "reports"

feature_names = list(extract_url_features("https://example.com"))


def load_features(filename):
    features = []
    labels = []

    with (data_folder / filename).open(
        encoding="utf-8", newline=""
    ) as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != feature_names + ["label"]:
            raise ValueError(f"Unexpected feature columns in {filename}")

        for row in reader:
            if row["label"] not in ("0", "1"):
                raise ValueError(f"Invalid label in {filename}")

            features.append([
                float(row[name]) for name in feature_names
            ])
            labels.append(int(row["label"]))

    X = np.array(features, dtype=np.float32)
    y = np.array(labels, dtype=np.int64)

    if X.size == 0 or not np.isfinite(X).all():
        raise ValueError(f"Empty or invalid feature data in {filename}")

    if set(y.tolist()) != {0, 1}:
        raise ValueError(f"Both classes are required in {filename}")

    return X, y


X_train, y_train = load_features("deepurlbench_train_features.csv")
X_val, y_val = load_features("deepurlbench_validation_features.csv")

print("Training shape:", X_train.shape)
print("Validation shape:", X_val.shape)

model = RandomForestClassifier(
    n_estimators=100,
    max_depth=20,
    min_samples_leaf=2,
    random_state=42,
    n_jobs=-1,
)

print("\nTraining Random Forest...")
start = time.perf_counter()
model.fit(X_train, y_train)
training_seconds = time.perf_counter() - start

predictions = model.predict(X_val)

accuracy = accuracy_score(y_val, predictions)
balanced_accuracy = balanced_accuracy_score(y_val, predictions)
matrix = confusion_matrix(y_val, predictions, labels=[0, 1])

report = classification_report(
    y_val,
    predictions,
    labels=[0, 1],
    target_names=["Phishing", "Benign"],
    output_dict=True,
    zero_division=0,
)

# Simple reference: always predict the most common training class.
majority_class = int(np.bincount(y_train).argmax())
majority_accuracy = accuracy_score(
    y_val,
    np.full_like(y_val, majority_class),
)

print(f"\nTraining time: {training_seconds:.2f} seconds")
print(f"Majority baseline accuracy: {majority_accuracy:.4f}")
print(f"Random Forest validation accuracy: {accuracy:.4f}")
print(f"Validation balanced accuracy: {balanced_accuracy:.4f}")

print("\nValidation Classification Report")
print(classification_report(
    y_val,
    predictions,
    labels=[0, 1],
    target_names=["Phishing", "Benign"],
    digits=4,
    zero_division=0,
))

print("Confusion matrix — order: Phishing, Benign")
print("Rows = actual; columns = predicted")
print(matrix)

model_folder.mkdir(parents=True, exist_ok=True)
report_folder.mkdir(parents=True, exist_ok=True)

joblib.dump(
    {
        "model": model,
        "feature_names": feature_names,
        "label_mapping": {0: "phishing", 1: "benign"},
        "sklearn_version": sklearn.__version__,
    },
    model_folder / "deepurlbench_random_forest_v1.joblib",
)

results = {
    "evaluation_split": "validation",
    "training_rows": len(y_train),
    "validation_rows": len(y_val),
    "feature_names": feature_names,
    "model_parameters": model.get_params(),
    "sklearn_version": sklearn.__version__,
    "training_seconds": training_seconds,
    "majority_baseline_accuracy": majority_accuracy,
    "accuracy": accuracy,
    "balanced_accuracy": balanced_accuracy,
    "dataset": "DeepURLBench domain-disjoint subset",
    "training_file": "deepurlbench_train_features.csv",
    "validation_file": "deepurlbench_validation_features.csv",
    "classification_report": report,
    "confusion_matrix_label_order": [0, 1],
    "confusion_matrix": matrix.tolist(),
}

(report_folder / "deepurlbench_ml_validation_v1.json").write_text(
    json.dumps(results, indent=2),
    encoding="utf-8",
)

print("\nSaved model: models/deepurlbench_random_forest_v1.joblib")
print("Saved report: reports/deepurlbench_ml_validation_v1.json")