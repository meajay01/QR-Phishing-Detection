
from urllib.parse import urlparse, parse_qs

upi = input("Enter decoded QR data: ").strip()

url = urlparse(upi)

if url.scheme == "upi" and url.netloc == "pay":
    details = parse_qs(url.query)

    print("\nUPI Payment Details")
    print("UPI ID:", details.get("pa", ["Not found"])[0])
    print("Payee Name:", details.get("pn", ["Not found"])[0])
    print("Merchant Category:", details.get("mc", ["Not found"])[0])
    print("Amount:", details.get("am", ["Not specified"])[0])
    print("Currency:", details.get("cu", ["Not found"])[0])
else:
    print("Not a valid UPI payment URI")
