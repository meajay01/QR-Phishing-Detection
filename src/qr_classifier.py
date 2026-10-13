from urllib.parse import urlsplit


def identify_qr_type(data):
    data = data.strip()

    if not data:
        return "INVALID"

    try:
        parsed = urlsplit(data)

        if parsed.scheme == "upi":
            if parsed.netloc.lower() == "pay":
                return "UPI"
            return "INVALID"

        if parsed.scheme in ("http", "https"):
            if parsed.hostname and not any(char.isspace() for char in data):
                return "URL"
            return "INVALID"

        if parsed.scheme:
            return "UNSUPPORTED"

        return "TEXT"

    except ValueError:
        return "INVALID"


if __name__ == "__main__":
    qr_data = input("Enter decoded QR data: ")
    qr_type = identify_qr_type(qr_data)

    print("QR Type:", qr_type)
    print("Security status: Not checked")