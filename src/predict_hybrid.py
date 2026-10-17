import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

import joblib
import numpy as np
import sklearn
import torch

from url_cnn import URLCharCNN, encode_url
from url_features import extract_url_features

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class HybridPredictor:
    def __init__(self):
        torch.set_num_threads(min(4, os.cpu_count() or 1))

        self.config = json.loads(
            (MODELS / "deepurlbench_hybrid_v1.json")
            .read_text(encoding="utf-8")
        )

        rf_path = MODELS / "deepurlbench_random_forest_v1.joblib"
        cnn_path = MODELS / "deepurlbench_char_cnn_v1.pt"

        expected = {
            "rf_model": rf_path.name,
            "cnn_model": cnn_path.name,
            "rf_model_sha256": file_hash(rf_path),
            "cnn_model_sha256": file_hash(cnn_path),
            "rf_weight": 0.5,
            "cnn_weight": 0.5,
            "phishing_threshold": 0.5,
        }

        for key, value in expected.items():
            if self.config.get(key) != value:
                raise ValueError(f"Frozen configuration mismatch: {key}")

        # Load only the model files created by this project.
        bundle = joblib.load(rf_path)

        if bundle["sklearn_version"] != sklearn.__version__:
            raise ValueError("scikit-learn version mismatch.")

        if bundle["label_mapping"] != {0: "phishing", 1: "benign"}:
            raise ValueError("Unexpected RF label mapping.")

        self.rf = bundle["model"]
        self.feature_names = bundle["feature_names"]
        classes = list(self.rf.classes_)

        if set(classes) != {0, 1}:
            raise ValueError("Unexpected RF classes.")

        self.phishing_column = classes.index(0)

        checkpoint = torch.load(
            cnn_path, map_location="cpu", weights_only=True
        )

        if checkpoint["label_mapping"] != {0: "phishing", 1: "benign"}:
            raise ValueError("Unexpected CNN label mapping.")

        self.encoder = checkpoint["encoder_config"]
        self.cnn = URLCharCNN(
            self.encoder["vocab_size"], self.encoder["pad_id"]
        )
        self.cnn.load_state_dict(checkpoint["model_state_dict"])
        self.cnn.eval()

    def predict(self, url):
        if not isinstance(url, str):
            raise ValueError("URL must be text.")

        url = url.strip()

        if not url or any(char.isspace() for char in url):
            raise ValueError("Enter a URL without spaces or line breaks.")

        parsed = urlsplit(url)

        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            raise ValueError("Enter a complete http:// or https:// URL.")

        # Raises ValueError for malformed port values.
        _ = parsed.port

        features = extract_url_features(url)

        if set(features) != set(self.feature_names):
            raise ValueError("Feature extractor does not match the model.")

        X = np.array(
            [[features[name] for name in self.feature_names]],
            dtype=np.float32,
        )

        if not np.isfinite(X).all():
            raise ValueError("Non-finite URL features.")

        rf_score = float(
            self.rf.predict_proba(X)[0, self.phishing_column]
        )

        tokens = torch.tensor(
            [encode_url(url, self.encoder)],
            dtype=torch.long,
        )

        with torch.no_grad():
            logits = self.cnn(tokens)
            cnn_score = float(torch.softmax(logits, dim=1)[0, 0].item())

        hybrid_score = (
            self.config["rf_weight"] * rf_score
            + self.config["cnn_weight"] * cnn_score
        )

        if not np.isfinite([rf_score, cnn_score, hybrid_score]).all():
            raise ValueError("Non-finite model scores.")

        used_text = url[:self.encoder["max_length"]]
        unknown_count = sum(
            char not in self.encoder["char_to_id"]
            for char in used_text
        )

        return {
            "prediction": (
                "phishing"
                if hybrid_score >= self.config["phishing_threshold"]
                else "benign"
            ),
            "rf_phishing_score": rf_score,
            "cnn_phishing_score": cnn_score,
            "hybrid_phishing_score": hybrid_score,
            "cnn_truncated": len(url) > self.encoder["max_length"],
            "cnn_unknown_characters": unknown_count,
        }


def print_prediction(result):
    print("\nHybrid prediction:", result["prediction"].upper())
    print(f"RF phishing score: {result['rf_phishing_score']:.4f}")
    print(f"CNN phishing score: {result['cnn_phishing_score']:.4f}")
    print(f"Hybrid phishing score: {result['hybrid_phishing_score']:.4f}")

    if result["cnn_truncated"]:
        print("CNN input truncated to the first 256 characters.")

    if result["cnn_unknown_characters"]:
        print(
            "CNN unknown characters:",
            result["cnn_unknown_characters"],
        )

    print("Model estimate only; website safety is not verified.")
    print("Scores are not calibrated probabilities.")


def main():
    try:
        predictor = HybridPredictor()
        url = input("Enter URL: ")
        print_prediction(predictor.predict(url))
    except (OSError, ValueError, RuntimeError) as error:
        print("Error:", error)


if __name__ == "__main__":
    main()