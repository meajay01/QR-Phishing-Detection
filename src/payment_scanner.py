import argparse
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import cv2

from qr_classifier import identify_qr_type

ROOT = Path(__file__).resolve().parents[1]


def scan_qr(image_path):
    image = cv2.imread(str(image_path))

    if image is None:
        print("Image not found or could not be read:", image_path)
        return

    detector = cv2.QRCodeDetector()
    data, points, _ = detector.detectAndDecode(image)

    if not data:
        print("QR code not detected or could not be decoded.")
        return

    print("QR Data:", data)
    qr_type = identify_qr_type(data)
    print("QR Type:", qr_type)

    if qr_type == "UPI":
        parsed = urlsplit(data.strip())
        details = parse_qs(parsed.query)

        print("\nUPI Payment Details")
        print("UPI ID:", details.get("pa", ["Not found"])[0])
        print("Payee Name:", details.get("pn", ["Not found"])[0])
        print("Merchant Category:", details.get("mc", ["Not found"])[0])
        print("Amount:", details.get("am", ["Not specified"])[0])
        print("Currency:", details.get("cu", ["Not found"])[0])
        print("\nSecurity status: Not checked.")
        print("UPI recipient legitimacy is not verified.")

    elif qr_type == "URL":
        print("Website URL:", data)

        # Load ML/DL dependencies and models only for URL QR codes.
        try:
            from predict_hybrid import HybridPredictor, print_prediction

            predictor = HybridPredictor()
            result = predictor.predict(data)
            print_prediction(result)

        except (OSError, ValueError, RuntimeError, ImportError) as error:
            print("URL analysis could not be completed:", error)
            print("Security status: Not assessed.")

    elif qr_type == "TEXT":
        print("Plain text:", data)
        print("Security status: Not assessed.")

    elif qr_type == "UNSUPPORTED":
        print("This QR content type is not supported yet.")
        print("Security status: Not assessed.")

    else:
        print("Invalid QR content.")
        print("Security status: Not assessed.")


def main():
    parser = argparse.ArgumentParser(
        description="Decode a QR image and route its content."
    )
    parser.add_argument(
        "image",
        nargs="?",
        type=Path,
        default=ROOT / "datasets/raw/test_qr.jpeg",
        help="Path to the QR image",
    )
    args = parser.parse_args()
    scan_qr(args.image)


if __name__ == "__main__":
    main()