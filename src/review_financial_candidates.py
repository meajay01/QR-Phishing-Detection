"""Offline screening. Does not visit URLs, relabel data, or evaluate models."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from pathlib import Path
from urllib.parse import urlsplit

EVIDENCE = {
    "akbank.com": ("bank_domain_evidence", "https://www.akbank.com/blog/ticari-kredi-nedir", "Official Akbank page links corporate banking host. Exact historical path/case not verified."),
    "allianzbank.it": ("bank_domain_evidence", "https://www.allianzbank.it/operativita/accesso-area-clienti.html", "Official bank page links servizi.allianzbank.it. Historical OTP path not verified."),
    "alpinebank.com": ("bank_domain_evidence", "https://www.alpinebank.com/", "Official banking site; candidate informational page not independently verified."),
    "bankofamerica.com": ("bank_domain_evidence", "https://www.bankofamerica.com/", "Official banking domain. Evidence does not certify every subdomain or path."),
    "paypal.com": ("payment_platform_evidence", "https://www.paypal.com/uk/webapps/mpp/digital-wallet/send-receive-money/paypal-me", "Official payment platform; historical webscr URL not independently verified."),
    "paypal.me": ("payment_platform_recipient_unverified", "https://www.paypal.com/uk/webapps/mpp/digital-wallet/send-receive-money/paypal-me", "Official personal payment-link service. Recipient legitimacy is not established."),
    "paypalobjects.com": ("payment_asset_domain_evidence", "https://www.paypal.com/is/cshelp/article/paypal-pay-links-and-buttons-troubleshooting-tips-help1137", "Official PayPal documentation references asset domain. Assets are not checkout pages."),
    "worldpay.com": ("payment_platform_evidence", "https://worldpay.com/en", "Official payment platform; historical splogin URL not independently verified."),
    "jobbank.gc.ca": ("outside_payment_scope_evidence", "https://www.jobbank.gc.ca/jobsearch/", "Government job-search service. Candidate employment URLs are outside payment/login benchmark scope."),
    "kotobank.jp": ("outside_payment_scope_evidence", "https://kotobank.jp/dictionary/", "Dictionary service. Candidate dictionary entries are outside payment/login benchmark scope."),
}

# Explicit lexical review flags, NOT evidence of maliciousness.
PRIORITY_REVIEW = set("""
amazon-payments-safe-purchase.com amzserverupdatepayment3.com
paypal-konto.net paypallli-user.ml caixabank-clientes.info
sebankofamerica.com hheartlandpaymentsystems.com dkkonto-danske.com
commezbanking.de metrobankuks.com stripe-forum1.xyz
cachelnternetbanklng-0147lbwml8y4pwdf75sd32zifoe83wmpad.com
""".split())
SHARED_HOSTS = set("atlassian.net wordpress.com tistory.com xtgem.com doodlekit.com myworkdayjobs.com".split())

def annotate(row):
    parsed = urlsplit(row["url"])
    path = parsed.path.lower()
    domain = row["domain_group"]
    flags = []
    if domain in PRIORITY_REVIEW:
        flags.append("brand_like_naming_requires_investigation")
    if domain in SHARED_HOSTS:
        flags.append("shared_platform_tenant_unverified")
    if re.search(r"\.(png|jpg|jpeg|gif|svg|ico|css|js|woff2?|ttf)$", path):
        flags.append("static_asset_path")
    if re.search(r"\.(pdf|zip|rar|7z)$", path):
        flags.append("document_or_archive_path")
    if any(term in path for term in ("unsubscribe", "manageunsub", "link-tracker", "tracking", "/trk", "/ls/click", "open.aspx", "/w/track/")):
        flags.append("tracking_or_subscription_path_hint")
    if any(term in path for term in ("/news/", "/blog/", "/word/", "/jobsearch/", "/careers/")):
        flags.append("informational_or_employment_path_hint")
    if ";jsessionid=" in path or ";weblogicsession=" in path:
        flags.append("session_identifier_in_path")
    if re.search(r"[^/@\s]+@[^/\s]+\.[^/\s]+", parsed.path):
        flags.append("email_like_value_in_path")
    if not path:
        flags.append("root_url_purpose_unknown")
    if domain == "paypal.me":
        flags.append("payment_recipient_unverified")
    if domain == "agenbbmindustripertamina.com":
        flags.append("incidental_stripe_substring_match")
    status, source, note = EVIDENCE.get(domain, (
        "unverified", "", "No independent domain evidence recorded in this review."
    ))
    if "static_asset_path" in flags or "document_or_archive_path" in flags or status == "outside_payment_scope_evidence":
        decision = "exclude_from_strict_payment_login_page_subset"
    elif domain in PRIORITY_REVIEW:
        decision = "hold_for_label_investigation"
    else:
        decision = "hold_for_url_and_scope_verification"
    return {**row, "domain_evidence_status": status,
            "evidence_url": source, "evidence_checked_on": "2026-10-23" if source else "",
            "evidence_note": note, "screening_flags": "|".join(flags),
            "triage_decision": decision, "verified_url_label": "",
            "independent_test_eligible": "false"}

def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=root / "datasets/processed/financial_benign_candidates_review.csv")
    parser.add_argument("--output-dir", type=Path, default=root / "datasets/processed")
    parser.add_argument("--report", type=Path, default=root / "reports/financial_candidate_screening_v1.json")
    args = parser.parse_args()
    destination = args.output_dir / "financial_candidates_screened_v1.csv"
    if destination.exists() or args.report.exists():
        raise FileExistsError("Output/report exists. Preserve existing review before rerunning.")
    with args.input.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames
        required = {"url", "source_label", "domain_group", "matched_terms", "first_seen", "source", "source_split", "review_status"}
        if not required.issubset(columns or []):
            raise ValueError("Required candidate columns missing")
        rows = list(reader)
    if not rows or any(r["source_label"] != "1" or r["source_split"] != "deepurlbench_train" for r in rows):
        raise ValueError("Expected nonempty benign-labelled DeepURLBench training candidates")
    reviewed = [annotate(r) for r in rows]
    flags = Counter(flag for r in reviewed for flag in r["screening_flags"].split("|") if flag)
    summary = {
        "scope": "Complete offline screening; selected-domain evidence checks only",
        "review_date": "2026-10-23",
        "input_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(),
        "input_rows": len(rows), "unique_urls": len({r["url"] for r in rows}),
        "domain_groups": len({r["domain_group"] for r in rows}),
        "source_labels": dict(Counter(r["source_label"] for r in rows)),
        "source_splits": dict(Counter(r["source_split"] for r in rows)),
        "source_first_seen_min": min(r["first_seen"] for r in rows),
        "source_first_seen_max": max(r["first_seen"] for r in rows),
        "schemes": dict(Counter(urlsplit(r["url"]).scheme for r in rows)),
        "rows_with_query_string": sum(bool(urlsplit(r["url"]).query) for r in rows),
        "domains_with_recorded_evidence": len({r["domain_group"] for r in reviewed if r["evidence_url"]}),
        "rows_with_recorded_domain_evidence": sum(bool(r["evidence_url"]) for r in reviewed),
        "domain_evidence_status_rows": dict(Counter(r["domain_evidence_status"] for r in reviewed)),
        "triage_decision_rows": dict(Counter(r["triage_decision"] for r in reviewed)),
        "flags_nonexclusive": dict(flags),
        "new_verified_benign_url_labels": 0,
        "independent_test_eligible_rows": 0,
        "original_columns_preserved": True,
        "model_evaluation_performed": False,
        "limitations": [
            "Keyword-selected training subset: selection bias and no independent test eligibility.",
            "No automatic label changes. Suspicious naming does not prove phishing.",
            "Current domain evidence does not establish historical URL safety, content, or recipient honesty.",
            "All 416 rows screened structurally; only 10 selected domains have external evidence.",
            "Lexical flags infer possible page purpose and are not content verification.",
            "Not a UPI fraud dataset; no balanced payment benchmark is established.",
            "Do not remove rows from frozen benchmarks or retrain based on this screening alone."
        ],
    }
    # Preserve every original field, order, and value; no visits to candidate URLs.
    assert all(all(a[k] == b[k] for k in columns) for a, b in zip(rows, reviewed))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    with destination.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(reviewed[0]))
        writer.writeheader()
        writer.writerows(reviewed)
    with args.report.open("x", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print(json.dumps(summary, indent=2))

if __name__ == "__main__":
    main()
