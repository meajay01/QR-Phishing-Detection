import csv
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import (
    accuracy_score,
    balanced_accuracy_score,
    classification_report,
    confusion_matrix,
)
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from url_cnn import URLCharCNN, encode_url

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
MODEL_PATH = ROOT / "models/deepurlbench_char_cnn_v1.pt"
REPORT_PATH = ROOT / "reports/deepurlbench_dl_validation_v1.json"

SEED = 42
BATCH_SIZE = 256
MAX_EPOCHS = 10
PATIENCE = 3


def load_dataset(path, config):
    tokens, labels = [], []

    with path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row["label"] not in ("0", "1"):
                raise ValueError(f"Unexpected label in {path.name}")

            tokens.append(encode_url(row["url"], config))
            labels.append(int(row["label"]))

    if set(labels) != {0, 1}:
        raise ValueError(f"Both classes required in {path.name}")

    return TensorDataset(
        torch.tensor(tokens, dtype=torch.long),
        torch.tensor(labels, dtype=torch.long),
    )


def evaluate(model, loader):
    model.eval()
    actual, predicted = [], []

    with torch.no_grad():
        for tokens, labels in loader:
            logits = model(tokens)
            predicted.extend(logits.argmax(dim=1).tolist())
            actual.extend(labels.tolist())

    return np.array(actual), np.array(predicted)


def main():
    if MODEL_PATH.exists() or REPORT_PATH.exists():
        raise FileExistsError(
            "v1 model/report already exists. Preserve it before rerunning."
        )

    torch.manual_seed(SEED)
    np.random.seed(SEED)
    torch.set_num_threads(min(4, os.cpu_count() or 1))

    config = json.loads(
        (ROOT / "models/deepurlbench_char_encoder_v1.json")
        .read_text(encoding="utf-8")
    )

    train_path = DATA / "deepurlbench_train.csv"
    validation_path = DATA / "deepurlbench_validation.csv"

    train_hash = hashlib.sha256(train_path.read_bytes()).hexdigest()
    if train_hash != config["training_file_sha256"]:
        raise ValueError("Training file differs from encoder source.")

    print("Loading and encoding train/validation URLs...", flush=True)
    train_data = load_dataset(train_path, config)
    validation_data = load_dataset(validation_path, config)

    generator = torch.Generator().manual_seed(SEED)
    train_loader = DataLoader(
        train_data,
        batch_size=BATCH_SIZE,
        shuffle=True,
        generator=generator,
        num_workers=0,
    )
    validation_loader = DataLoader(
        validation_data,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    model = URLCharCNN(config["vocab_size"], config["pad_id"])

    counts = torch.bincount(train_data.tensors[1], minlength=2)
    weights = len(train_data) / (2 * counts.float())

    criterion = nn.CrossEntropyLoss(weight=weights)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.001)

    print("Device: CPU")
    print("CPU threads:", torch.get_num_threads())
    print("Training rows:", len(train_data))
    print("Validation rows:", len(validation_data))
    print("Loss weights [phishing, benign]:", weights.tolist())
    print("Starting training...", flush=True)

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    history = []
    best_score = -1.0
    best_epoch = 0
    stale_epochs = 0
    training_start = time.perf_counter()

    for epoch in range(1, MAX_EPOCHS + 1):
        epoch_start = time.perf_counter()
        model.train()
        loss_numerator = 0.0
        loss_denominator = 0.0

        for batch_number, (tokens, labels) in enumerate(
            train_loader, start=1
        ):
            optimizer.zero_grad(set_to_none=True)
            logits = model(tokens)
            loss = criterion(logits, labels)

            if not torch.isfinite(loss):
                raise ValueError("Non-finite training loss.")

            loss.backward()
            optimizer.step()

            batch_weight = weights[labels].sum().item()
            loss_numerator += loss.item() * batch_weight
            loss_denominator += batch_weight

            if batch_number % 100 == 0:
                print(
                    f"Epoch {epoch}: batch "
                    f"{batch_number}/{len(train_loader)}",
                    flush=True,
                )

        actual, predicted = evaluate(model, validation_loader)
        balanced = float(balanced_accuracy_score(actual, predicted))
        accuracy = float(accuracy_score(actual, predicted))
        epoch_loss = loss_numerator / loss_denominator

        history.append({
            "epoch": epoch,
            "training_loss": epoch_loss,
            "validation_accuracy": accuracy,
            "validation_balanced_accuracy": balanced,
            "seconds": time.perf_counter() - epoch_start,
        })

        print(
            f"Epoch {epoch}/{MAX_EPOCHS} | loss={epoch_loss:.4f} | "
            f"val_acc={accuracy:.4f} | val_bal_acc={balanced:.4f} | "
            f"{history[-1]['seconds']:.1f}s",
            flush=True,
        )

        if balanced > best_score:
            best_score = balanced
            best_epoch = epoch
            stale_epochs = 0

            torch.save({
                "model_state_dict": model.state_dict(),
                "encoder_config": config,
                "architecture": "URLCharCNN_v1",
                "label_mapping": {0: "phishing", 1: "benign"},
                "epoch": epoch,
                "validation_balanced_accuracy": balanced,
                "torch_version": str(torch.__version__),
            }, MODEL_PATH)
        else:
            stale_epochs += 1

        if stale_epochs >= PATIENCE:
            print("Early stopping.", flush=True)
            break

    checkpoint = torch.load(
        MODEL_PATH, map_location="cpu", weights_only=True
    )
    model.load_state_dict(checkpoint["model_state_dict"])
    actual, predicted = evaluate(model, validation_loader)

    classification = classification_report(
        actual, predicted,
        labels=[0, 1],
        target_names=["Phishing", "Benign"],
        output_dict=True,
        zero_division=0,
    )
    matrix = confusion_matrix(actual, predicted, labels=[0, 1])

    results = {
        "dataset": "DeepURLBench domain-disjoint subset",
        "evaluation_split": "validation",
        "training_rows": len(train_data),
        "validation_rows": len(validation_data),
        "training_file_sha256": train_hash,
        "validation_file_sha256": hashlib.sha256(
            validation_path.read_bytes()
        ).hexdigest(),
        "seed": SEED,
        "batch_size": BATCH_SIZE,
        "max_epochs": MAX_EPOCHS,
        "patience": PATIENCE,
        "best_epoch": best_epoch,
        "selection_metric": "validation_balanced_accuracy",
        "optimizer": "Adam",
        "learning_rate": 0.001,
        "class_weights_order_0_1": weights.tolist(),
        "prediction_rule": "argmax over logits; classes [0, 1]",
        "accuracy": float(accuracy_score(actual, predicted)),
        "balanced_accuracy": float(
            balanced_accuracy_score(actual, predicted)
        ),
        "classification_report": classification,
        "confusion_matrix_label_order": [0, 1],
        "confusion_matrix": matrix.tolist(),
        "history": history,
        "training_and_validation_seconds": (
            time.perf_counter() - training_start
        ),
        "torch_version": str(torch.__version__),
        "test_evaluated": False,
    }

    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(
        json.dumps(results, indent=2) + "\n", encoding="utf-8"
    )

    print("\nBest epoch:", best_epoch)
    print(classification_report(
        actual, predicted,
        labels=[0, 1],
        target_names=["Phishing", "Benign"],
        digits=4,
        zero_division=0,
    ))
    print("Balanced accuracy:", round(results["balanced_accuracy"], 4))
    print("Confusion matrix [Phishing, Benign]:")
    print(matrix)
    print("Saved model:", MODEL_PATH)
    print("Saved report:", REPORT_PATH)


if __name__ == "__main__":
    main()