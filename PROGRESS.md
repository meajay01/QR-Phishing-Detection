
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
## Step 15 — Dataset Preparation and Splitting

### Completed
- Downloaded UCI PhiUSIIL dataset
- Inspected 235,795 rows
- Found no missing URLs, conflicting labels or unexpected labels
- Removed 425 duplicate URL entries
- Saved 235,370 unique URLs using only URL and label columns
- Preserved labels: 0 = phishing, 1 = legitimate
- Created domain-grouped splits with random_state=42
- Verified zero domain-group overlap between all split pairs

### Split Counts
- Train: 170,215 URLs
- Validation: 32,227 URLs
- Test: 32,928 URLs

### Reproducibility
- scikit-learn: 1.9.1
- tldextract: 5.4.0
- Uses bundled public suffix list without network fetching
- Private suffixes treated as ordinary domains
- Original URLs preserved except surrounding whitespace

### Dataset Source
https://archive.ics.uci.edu/dataset/967/phiusiil+phishing+url+dataset
License: CC BY 4.0

### Next Task
- Extract URL features
- Train the first ML baseline using training data
- Use validation data for model selection
- Reserve test data for final evaluation