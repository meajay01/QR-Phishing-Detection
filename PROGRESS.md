
## QR Scanner Development

### Completed
- Installed OpenCV
- Decoded a UPI payment QR code
- Extracted UPI ID, merchant name and other parameters
- Integrated QR decoding and UPI parsing

### Working Files
- src/qr_basics.py
- src/upi_parser.py
- src/payment_scanner.py

### Next Task
- Identify website QR and UPI payment QR automatically
- Add input validation and error handling
- Prepare phishing URL datasets
- Develop the first ML classification model

### Current Limitation
The system can decode QR codes but cannot yet
determine whether a payment recipient is fraudulent.
