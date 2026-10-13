import cv2
from urllib.parse import urlsplit, parse_qs
from qr_classifier import identify_qr_type


image = cv2.imread("datasets/raw/test_qr.jpeg")

if image is None:
    print("Image not found")

else:
    qr = cv2.QRCodeDetector()
    data, points, _ = qr.detectAndDecode(image)

    if not data:
        print("QR code not detected or could not be decoded")

    else:
        print("QR Data:", data)

        qr_type = identify_qr_type(data)
        print("QR Type:", qr_type)

        if qr_type == "UPI":
            url = urlsplit(data.strip())
            details = parse_qs(url.query)

            print("\nUPI Payment Details")
            print("UPI ID:", details.get("pa", ["Not found"])[0])
            print("Payee Name:", details.get("pn", ["Not found"])[0])
            print("Merchant Category:", details.get("mc", ["Not found"])[0])
            print("Amount:", details.get("am", ["Not specified"])[0])
            print("Currency:", details.get("cu", ["Not found"])[0])

        elif qr_type == "URL":
            print("Website URL:", data)
            print("Phishing analysis is pending")

        elif qr_type == "TEXT":
            print("Plain text:", data)

        elif qr_type == "UNSUPPORTED":
            print("This QR content type is not supported yet")

        else:
            print("Invalid QR content")

        print("\nSecurity status: Not checked")