# Financial candidate screening v1

Review date: 2026-10-23. Source: the uploaded financial_benign_candidates_review.csv.

All 416 rows (361 domain groups) received offline structural screening. This is not a complete independent legitimacy investigation. External evidence was recorded for 10 selected domains, covering 18 rows. The other 398 rows have no independent domain evidence recorded here. All original columns and values are preserved, and verified_url_label remains blank for every row.

The disjoint decision counts are:

- 26 rows: exclude from a strict payment/login **webpage** subset (12 static asset paths, 9 document/archive paths, 5 job-search/dictionary entries). This is a scope decision, not a maliciousness label.
- 12 rows: hold for label investigation because brand-like naming warrants review. These are not confirmed phishing URLs.
- 378 rows: hold for URL and scope verification. These are not accepted benign payment URLs.

Evidence checks confirm organizational domain/service context only. Current official pages cannot establish a 2012–2023 URL's historical safety. PayPal.Me platform identity does not authenticate the recipient. Exact historical paths, redirects, tenant content, and page case were not verified. Candidate URLs were not fetched.

The screening flags are nonexclusive and lexical, not content classifications. There are 155 root URLs, 6 paths containing session identifiers, and 2 paths containing email-like values. Keep row-level CSVs in the ignored datasets/processed folder; do not post these raw URLs in evaluation slides or GitHub reports. The JSON summary contains no candidate URLs.

Every row is from deepurlbench_train. None is an independent test example for the existing RF/CNN/hybrid models. Do not merge this subset with 4,561 unseen phishing examples and describe the result as an independent two-class test. No new safety labels, model training, or evaluation occurred. No UPI recipient labels are available.

## Files

- src/review_financial_candidates.py: standard-library-only offline screening script, including the dated evidence map.
- datasets/processed/financial_candidates_screened_v1.csv: all 416 rows with separate screening annotations.
- reports/financial_candidate_screening_v1.json: counts, input SHA256, and limitations.
- PROGRESS_APPEND.md: text to append to the project's PROGRESS.md (do not replace the existing progress file).

## Install into the existing project

Extract this bundle into a temporary folder. Copy each file into the matching project folder. Preserve the original candidate CSV. The reviewed CSV and JSON are already generated; do not run the script again with these outputs present. If reproducing separately, the script accepts --input, --output-dir, and --report and refuses to overwrite outputs.

After reviewing the changes, stage only the new Python script, JSON summary, the split_dataset.py import change, find_financial_candidates.py, and PROGRESS.md. Do not stage the datasets folder. The original models, data labels, and frozen test results should remain unchanged.

## Next research decision

The current collection does not resolve the lack of independently verified benign payment URLs. Retain it as an exploratory review set. Source fresh benign URLs with recorded organizational evidence and page purpose, then check overlap against all six original split-domain sets. Historical phishing examples also require an explicit temporal-mismatch limitation. A phishing-only external recall study is possible separately, but cannot provide a two-class accuracy or benign false-positive rate.
