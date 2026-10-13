
import cv2
from urllib.parse import urlparse, parse_qs

image = cv2.imread("datasets/raw/test_qr.jpeg")

if image is None:
    print("Image not found")
else:
    qr = cv2.QRCodeDetector()
    data, points, _ = qr.detectAndDecode(image)

    if not data:
        print("QR code not detected")
    else:
        print("QR Data:", data)

        url = urlparse(data)

        if url.scheme == "upi" and url.netloc == "pay":
            details = parse_qs(url.query)

            print("\nUPI Payment Details")
            print("UPI ID:", details.get("pa", ["Not found"])[0])
            print("Payee Name:", details.get("pn", ["Not found"])[0])
            print("Merchant Category:", details.get("mc", ["Not found"])[0])
            print("Amount:", details.get("am", ["Not specified"])[0])
            print("Currency:", details.get("cu", ["Not found"])[0])
        else:
            print("Not a UPI payment QR")
