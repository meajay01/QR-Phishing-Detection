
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
## Step 16 — URL Feature Extraction

### Completed
- Created reusable extract_url_features() in src/url_features.py
- Extracted 14 numerical features directly from URL text
- Added src/build_features.py to process the existing splits
- Preserved row order and original labels
- Verified output row counts and label counts match each input split
- Feature extraction runs offline without opening websites

### Generated Files
- train_features.csv: 170,215 rows
- validation_features.csv: 32,227 rows
- test_features.csv: 32,928 rows

### Label Mapping
- 0 = phishing
- 1 = legitimate
- Label is the prediction target, not an input feature

### Current Status
- Features prepared; no model trained yet
- Test features generated but not used for model selection

### Next Task
- Train the first ML baseline on training features
- Evaluate on validation features
- Keep the test set reserved for final evaluation
## Step 17 — Random Forest ML Baseline

### Completed
- Trained Random Forest on 170,215 URLs with 14 features
- Parameters: 100 trees, max_depth=20, min_samples_leaf=2
- random_state=42
- Evaluated on 32,227 validation URLs
- Saved model: models/random_forest_v1.joblib
- Saved report: reports/ml_validation_v1.json

### Validation Results
- Accuracy: 99.57%
- Phishing precision: 99.87%
- Phishing recall: 98.98%
- Phishing F1: 99.42%
- Phishing detected: 11,902
- Phishing missed: 123
- Legitimate correctly classified: 20,187
- False alarms: 15
- Majority baseline accuracy: 62.69%
- Training time on local machine: 2.07 seconds

### Limitations
- Results apply to this dataset's validation split
- Real-world generalization is not established
- Final test evaluation remains pending
- DL and Hybrid models remain pending
- UPI recipient fraud detection is not implemented

### Next Task
- Load the saved model and predict an individual URL
- Inspect model behavior and possible dataset shortcuts
## Step 18 — Individual Prediction and Dataset Bias Audit

### Completed
- Added src/predict_url.py to load the saved ML model
- Tested individual example URLs
- Added src/audit_dataset.py to inspect training URL formats

### Finding
All 94,531 legitimate training URLs use HTTPS, start with www.,
and have an empty path and no query string.

Phishing training URLs contain more varied URL formats.
This creates a risk of learning collection/format shortcuts.

### Interpretation
- Validation accuracy of 99.57% remains a measured result
- It does not establish real-world phishing detection reliability
- Domain-separated splitting does not eliminate format bias
- Individual example URL predictions revealed generalization concerns
- Model v1 is retained as an initial baseline, not a final detector

### Next Task
- Investigate a complementary dataset with broader legitimate URL formats
- Audit its provenance, labels, duplicates and collection bias
- Keep the existing test set reserved
## Step 19 — DeepURLBench inspection (in progress)

- Installed and verified PyArrow 26.0.0.
- Inspected 184 Parquet files across two subsets.
- urls_without_dns: 22,192,924 rows.
  - benign: 12,673,935
  - phishing: 6,761,477
  - malware: 2,757,512
- urls_with_dns: 17,801,121 rows.
  - benign: 11,681,662
  - phishing: 4,622,850
  - mal: 1,496,609
- No missing URLs or labels found in either subset.
- Selected urls_without_dns for further URL-only investigation.
- Subsets have not been merged; overlap is not yet checked.
- Malware rows will not automatically be relabelled as phishing.

### Preliminary format audit

Reproducible 1% random row sample, seed 42:
- Benign: 126,517 sampled rows; zero unusable URLs.
- Phishing: 67,553 sampled rows; zero unusable URLs.
- HTTPS: benign 63.45%, phishing 53.94%.
- www prefix: benign 31.06%, phishing 4.70%.
- Other paths: benign 63.64%, phishing 48.59%.
- Queries and slash-only paths: both classes displayed 0.00%.

Benign formats are more varied than in the PhiUSIIL training data.
This preliminary audit does not establish that the dataset is unbiased.
Query/path representation needs investigation before dataset selection.

Next:
- Investigate URL representation and dataset preprocessing.
- Check duplicates, conflicting labels, and domain overlap.
- Prepare a manageable dataset and leakage-controlled splits.
- Preserve existing baseline results and reserve test evaluation.
### Step 19 update — Sampling, cleaning and domain filtering

- Created a reproducible 1% DeepURLBench candidate sample (seed 42).
- Included only benign (1) and phishing (0); excluded malware.
- Candidate rows: 194,070.
- Exact URL duplicates within sample: 0.
- Conflicting URL labels within sample: 0.
- Preserved source and first_seen as metadata, not model features.
- Made split_dataset.py import-safe using a main() guard.
- Reused the original get_domain_group() function for overlap checks.

Overlap with existing PhiUSIIL splits:
- Train: 3,484 domains / 14,953 candidate rows.
- Validation: 742 domains / 7,482 candidate rows.
- Test: 763 domains / 2,119 candidate rows.

Excluded all candidate rows on domains present in any PhiUSIIL split:
- Excluded rows: 24,554.
- Retained rows: 169,516.
- Benign (1): 110,017.
- Phishing (0): 59,499.
- Retained domain groups: 115,548.
- Domain overlap with existing PhiUSIIL splits: 0.

Limitations:
- Duplicate/conflict checks cover the selected sample only.
- Query/path preprocessing remains unconfirmed.
- Domain separation does not establish absence of dataset bias.
- No new model training or test-set evaluation performed.

Next: Create separate domain-disjoint train/validation/test splits
for the retained DeepURLBench subset.

Source: https://github.com/deepinstinct-algo/DeepURLBench
License: CC BY-NC 4.0; retain attribution and noncommercial restrictions.
### Step 19 completed — DeepURLBench splits and features

Created separate domain-group splits using random_state=42:

| Split | Rows | Domains | Benign (1) | Phishing (0) |
|---|---:|---:|---:|---:|
| Train | 113069 | 80883 | 77508 | 35561 |
| Validation | 19693 | 17332 | 16319 | 3374 |
| Test | 36754 | 17333 | 16190 | 20564 |

- Domain overlap between every pair of splits: 0.
- Generated 14 URL features using the existing extract_url_features().
- Feature row counts match the corresponding URL splits.
- source and first_seen are excluded from model features.
- Existing PhiUSIIL datasets and features are preserved.
- Class proportions differ substantially between splits.
- Report phishing precision, recall, F1 and balanced accuracy
  alongside accuracy during evaluation.
- Dataset preprocessing/query-representation limitations remain.
- No DeepURLBench model training or test evaluation performed yet.

Next: Train a separate Random Forest baseline on DeepURLBench
training features and evaluate on its validation split only.

## Step 20 — DeepURLBench Random Forest baseline completed

- Training rows: 113,069; validation rows: 19,693.
- Used 14 URL features.
- Random Forest: 100 trees, max_depth=20,
  min_samples_leaf=2, random_state=42.
- Training time: 2.45 seconds.
- Majority baseline validation accuracy: 0.8287.
- Model validation accuracy: 0.8444.
- Balanced accuracy: 0.6233.
- Phishing precision: 0.5950.
- Phishing recall: 0.2869.
- Phishing F1: 0.3871.
- Confusion matrix, label order [phishing, benign]:
  [[968, 2406], [659, 15660]].
- Model: models/deepurlbench_random_forest_v1.joblib.
- Report: reports/deepurlbench_ml_validation_v1.json.

Interpretation:
The model missed 2,406 of 3,374 validation phishing URLs.
Accuracy is only modestly above the majority baseline.
This model is a comparison baseline, not deployment-ready.
Results are not directly comparable with PhiUSIIL validation scores.
No test-set model evaluation has been performed.

Next:
Develop a character-level URL deep-learning baseline using the
same fixed DeepURLBench splits, then evaluate a hybrid approach.
## Step 21 — Character-level CNN baseline completed

- PyTorch: 2.14.1+cpu; training on CPU with 4 threads.
- Vocabulary built from training URLs only.
- Vocabulary size: 65, including PAD and UNK.
- Maximum sequence length: 256; right padding; case preserved.
- Truncated training URLs: 1,147 (approximately 1.01%).
- Architecture: embedding, Conv1d, masked global max pooling,
  dense layer, dropout, and two output logits.
- Trainable parameters: 14,530.
- Label mapping: phishing=0, benign=1.
- Training rows: 113,069; validation rows: 19,693.
- Adam learning rate: 0.001; batch size: 256.
- Used class-weighted cross-entropy based on training counts.
- Completed 10 epochs.
- Best checkpoint: epoch 9, selected by validation balanced accuracy.

Validation results:
- Accuracy: 0.8667.
- Balanced accuracy: 0.7969.
- Phishing precision: 0.5956.
- Phishing recall: 0.6909.
- Phishing F1: 0.6397.
- Confusion matrix, order [phishing, benign]:
  [[2331, 1043], [1583, 14736]].

Compared with the RF baseline on the same validation split:
- Higher phishing recall and F1, but more benign false alarms.
- Training policies differ: CNN uses class-weighted loss.
- Validation was used for checkpoint selection; these are
  development results, not independent final test results.
- No test-set model evaluation performed.

Saved model: models/deepurlbench_char_cnn_v1.pt
Saved report: reports/deepurlbench_dl_validation_v1.json

Next: Build and validate a hybrid RF + CNN score ensemble.
Hybrid improvement is not guaranteed.
## Step 22 — RF + CNN hybrid baseline completed

- Combined phishing scores using fixed equal weights:
  0.5 * RF score + 0.5 * CNN score.
- Decision: phishing (0) when combined score >= 0.5.
- Scores are not calibrated probabilities.
- Both models received the same validation URLs in the same order.
- No retraining or test-set evaluation performed.

Hybrid validation results:
- Accuracy: 0.8918.
- Balanced accuracy: 0.7668.
- Phishing precision: 0.7346.
- Phishing recall: 0.5768.
- Phishing F1: 0.6462.
- Confusion matrix, order [phishing, benign]:
  [[1946, 1428], [703, 15616]].

Compared with CNN:
- Higher accuracy, phishing precision, and slightly higher phishing F1.
- Lower phishing recall and balanced accuracy.
- 880 fewer benign false alarms, but 385 more missed phishing URLs.

These are development validation results. CNN checkpoint selection
used this validation split. Independent test evaluation remains pending.

Configuration: models/deepurlbench_hybrid_v1.json
Report: reports/deepurlbench_hybrid_validation_v1.json

Next: Freeze the v1 models and decision rules, then evaluate all
three on the reserved DeepURLBench test split without test-based tuning.
## Step 23 — Frozen v1 test evaluation completed

- Evaluated 36,754 reserved DeepURLBench test URLs.
- Test labels: 20,564 phishing; 16,190 benign.
- Verified saved model hashes and frozen hybrid settings.
- Hybrid weights: RF=0.5, CNN=0.5; phishing threshold=0.5.
- No test-based tuning performed.

| Metric | RF | CNN | Hybrid |
|---|---:|---:|---:|
| Accuracy | 0.7948 | 0.8613 | 0.8809 |
| Balanced accuracy | 0.8136 | 0.8665 | 0.8898 |
| Phishing precision | 0.9677 | 0.9206 | 0.9671 |
| Phishing recall | 0.6551 | 0.8230 | 0.8148 |
| Phishing F1 | 0.7813 | 0.8691 | 0.8845 |

Confusion matrices, order [phishing, benign]:
- RF: [[13471, 7093], [450, 15740]].
- CNN: [[16925, 3639], [1459, 14731]].
- Hybrid: [[16756, 3808], [570, 15620]].

Hybrid achieved the highest test accuracy, balanced accuracy and
phishing F1 among these three fixed configurations.
CNN had higher phishing recall; RF had fewer benign false alarms.

Limitations:
- Results apply to this sampled, filtered dataset and split.
- Dataset representation and class-distribution limitations remain.
- Scores are not calibrated safety probabilities.
- The test set is now evaluated. Any future test-informed changes
  require fresh held-out data for an independent final assessment.

Report: reports/deepurlbench_test_v1.json
Manifest: models/deepurlbench_test_manifest_v1.json

Next: Integrate frozen hybrid inference with URL input and QR routing.
## Step 24 — Hybrid URL prediction and QR integration completed

- Added reusable HybridPredictor with frozen model hash checks.
- Preserved RF/CNN class mapping and feature order.
- Applied frozen weights RF=0.5, CNN=0.5 and threshold=0.5.
- Added HTTP/HTTPS input validation and invalid-port checks.
- Reported CNN truncation and unknown-character counts.
- Integrated Hybrid prediction into the URL branch of payment_scanner.py.
- Added optional QR image path argument.
- UPI branch extracts payment details without assessing recipient legitimacy.

Verified:
- Existing UPI QR decoding and payment-detail extraction.
- Generated URL QR decoded to the exact original URL.
- Direct URL and QR-based inference produced matching scores:
  RF=0.2600, CNN=0.3689, Hybrid=0.3144.
- Sample prediction: BENIGN.
- One unknown character occurrence reported by CNN encoder.
- No website visits or payment actions performed.

Limitations:
- Example checks verify integration, not detection accuracy.
- Model predictions do not verify website safety.
- Scores are not calibrated probabilities.
- Unknown characters and truncation remain input coverage limitations.

Next: Prepare evaluation demo, results summary and project documentation.



## Payment-focused dataset investigation — in progress

- PhishTank download was rate-limited; new-user registration unavailable.
- Inspected the Phishpedia five-brand archive without extracting
  or executing its webpage content.
- Read only info.txt metadata for financial-brand candidates.
- Extracted 6,549 records:
  - PayPal Inc.: 4,811
  - Chase Personal Banking: 1,085
  - Bank of America: 653
- Unique URL strings: 5,144.
- Duplicate rows beyond first: 1,405; currently preserved.
- Missing family IDs: 102 records.
- Missing observation timestamps: 0.
- Metadata parsing errors: 0.
- Used a documented cp1252 fallback for one manually inspected
  metadata member; other members retain UTF-8 validation.
- Preserved source member, brand, observation time and family ID.
- Recorded the source archive SHA-256 hash.
- No dataset URLs were visited by the extraction scripts.

Scope:
Historical financial-brand phishing candidates, not a verified
UPI-fraud dataset. Payment-page relevance still requires assessment.
Labels are inherited from the source phishing collection.

Next:
- Deduplicate while preserving source/family metadata.
- Check overlap with existing model datasets.
- Obtain and verify benign financial/payment examples.
- Define a common evaluation dataset before further training.



### Financial-brand phishing candidates — cleaning and filtering

- Consolidated 6,549 records into 5,144 unique URL strings.
- Preserved brand, family, timestamps and source-member metadata.
- Consolidated 1,405 duplicate rows.
- 22 unique URLs had multiple family IDs.
- 78 unique URLs had no family ID.

Checked against all existing PhiUSIIL and DeepURLBench splits:
- Exact URL matches: 7.
- Exact URL matches labelled benign in existing splits: 0.
- Candidate URLs on existing domains: 583.

Excluded candidates on any existing split's domains:
- Retained URLs: 4,561.
- Retained domain groups: 1,279.
- Domain overlap with existing splits: 0.

Output: datasets/processed/phishpedia_financial_disjoint.csv

Limitations:
- This collection contains phishing candidates only.
- Labels are historical and inherited from the source.
- Financial-brand impersonation does not establish payment-page relevance.
- Cross-source family overlap has not been checked.
- No model evaluation or retraining performed.

Next: Obtain and verify benign financial/payment URL candidates
before defining the evaluation dataset.
## Financial benign candidate discovery and screening — 2026-10-23

- Phishpedia benign archive download deferred because of its approximately 20 GB size and unavailable archive preview.
- Selected 416 keyword-matching URLs across 361 domain groups from 77,508 benign-labelled DeepURLBench training rows; no parsing errors.
- Moved GroupShuffleSplit import inside split_dataset.main so domain grouping can be reused without loading scikit-learn.
- Reinstalled the recorded NumPy version 2.5.4 after a DLL import failure. NumPy/scikit-learn imports and array sum check passed.
- Hybrid smoke test on the same example URL matched prior scores: RF 0.2600, CNN 0.3689, hybrid 0.3144. This is an inference check, not a new evaluation.
- Screened all 416 uploaded rows offline. Preserved original labels and columns. Recorded selected-domain evidence for 10 domains / 18 rows; 398 rows have no independent domain evidence recorded.
- Scope triage: 26 rows excluded from a strict payment/login webpage subset; 12 held for naming-related label investigation; 378 held for URL/scope verification. No row has a newly verified benign URL label.
- Source first_seen range: 2012-03-21 to 2023-03-06. No query strings in this subset. Current domain identity does not establish historical safety or recipient legitimacy.
- All rows originate from training; independent-test eligibility is zero. Original frozen datasets, models, and test metrics are unchanged.
- Next: obtain independently sourced benign financial/payment URLs with provenance and domain-overlap checks; do not claim a balanced payment benchmark or UPI fraud detector from this screening.




## External financial-brand phishing evaluation

- Evaluated 4,561 historical Phishpedia financial-brand phishing URLs.
- Domain overlap with all six existing dataset splits: zero.
- Frozen model hashes and hybrid settings verified before inference.
- Random Forest: 1,688 detected, 2,873 missed; phishing recall 37.01%.
- Character CNN: 3,559 detected, 1,002 missed; phishing recall 78.03%.
- Hybrid: 3,451 detected, 1,110 missed; phishing recall 75.66%.
- CNN detected 108 more phishing URLs than the hybrid on this collection.
- CNN inputs truncated: 144; inputs containing unknown characters: 2,756.
- No benign examples: false-positive rate and two-class performance
  cannot be established from this evaluation.
- Labels are inherited from the historical source. Cross-source
  campaign/family independence has not been verified.
- No websites visited, models retrained, or thresholds tuned.
- This does not evaluate UPI recipient legitimacy.
- These results are now observed; future tuning requires a fresh
  independent evaluation set.
- Next: obtain independently sourced, verified benign financial/payment
  examples and check overlap before evaluating false positives.


## Official banking URL pilot

- Screened 12 directory-listed bank domains against all six existing splits.
- Federal Bank overlapped with PhiUSIIL validation; 11 domains had no
  overlap in the initial check.
- Existing domain extractor groups new bank.in addresses under bank.in.
  Original splits and grouping configuration were preserved.
- Checked known old/new aliases for CSB Bank and City Union Bank:
  zero matches across all six splits. No existing bank.in-group rows.
- Created a two-URL pilot using official banking-link evidence.
- Frozen RF and Hybrid models classified both URLs as benign: 0/2
  pilot false alarms each.
- Frozen CNN classified both URLs as phishing: 2/2 pilot false alarms.
- City Union Bank hybrid phishing score: 0.4906, near the fixed 0.5 threshold.
- Neither input was truncated. CNN unknown-character counts: CSB 0,
  City Union Bank 1. These observations do not establish error causes.
- Two manually selected URLs are insufficient for a representative
  false-positive-rate estimate or final model selection.
- No thresholds changed, models retrained, or banking sessions accessed.
- Next: expand the officially sourced benign pilot using a collection
  rule fixed before inspecting additional model predictions.