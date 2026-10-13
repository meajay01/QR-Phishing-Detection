from pathlib import Path
from urllib.parse import urlsplit

import joblib
import numpy as np
import sklearn

from url_features import extract_url_features


project_root = Path(__file__).resolve().parents[1]
model_path = project_root / "models/random_forest_v1.joblib"


def predict_url(url, bundle):
    url = url.strip()

    if not url or any(char.isspace() for char in url):
        raise ValueError("Enter a URL without spaces or line breaks")

    parsed = urlsplit(url)

    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError("Enter a complete http:// or https:// URL")

    # Check for invalid port values.
    _ = parsed.port

    features = extract_url_features(url)
    feature_names = bundle["feature_names"]

    if set(features) != set(feature_names):
        raise ValueError("Feature extractor does not match saved model")

    # Use exactly the same feature order as training.
    X = np.array(
        [[features[name] for name in feature_names]],
        dtype=np.float32,
    )

    model = bundle["model"]
    prediction = int(model.predict(X)[0])
    probabilities = model.predict_proba(X)[0]

    scores = {
        int(label): float(score)
        for label, score in zip(model.classes_, probabilities)
    }

    return {
        "prediction": bundle["label_mapping"][prediction],
        "phishing_score": scores[0],
        "legitimate_score": scores[1],
    }


def main():
    if not model_path.is_file():
        print("Model file not found:", model_path)
        return

    # Load the model created by our own training script.
    bundle = joblib.load(model_path)

    if bundle["sklearn_version"] != sklearn.__version__:
        print("scikit-learn version differs from the training version.")
        return

    url = input("Enter URL: ")

    try:
        result = predict_url(url, bundle)

        print("\nModel prediction:", result["prediction"].upper())
        print(f"Phishing score: {result['phishing_score']:.4f}")
        print(f"Legitimate score: {result['legitimate_score']:.4f}")
        print("Model estimate only; website safety is not verified.")

    except ValueError as error:
        print("Error:", error)


if __name__ == "__main__":
    main()