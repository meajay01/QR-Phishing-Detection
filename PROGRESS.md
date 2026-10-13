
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
## Step 14 — Automatic QR Type Identification

### Completed
- Added src/qr_classifier.py with identify_qr_type()
- Integrated QR type identification into payment_scanner.py
- Tested URL, UPI, plain text, empty input and unsupported scheme
- Successfully tested the integrated scanner with a UPI QR image

### Current Limitations
- Type identification uses rules, not ML or DL
- UPI recipient authenticity is not verified
- Phishing detection is not implemented yet
- Website QR image testing is pending

### Next Task
- Prepare the phishing URL dataset
- Develop URL feature extraction and an ML baseline
