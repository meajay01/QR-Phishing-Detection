
import cv2
img = cv2.imread("datasets/raw/test_qr.jpeg")

if img is None:
    print("Image not found")
else:
    qr = cv2.QRCodeDetector()
    data, points, _ = qr.detectAndDecode(img)

    if data:
        print("QR Code Detected")
        print("Data:", data)
    else:
        print("QR Code not detected")
