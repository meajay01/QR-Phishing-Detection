import ast
import csv
import hashlib
import json
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = Path(r"D:\Sampled_phish_5brand.zip")
OUTPUT = ROOT / "datasets/processed/phishpedia_financial_candidates.csv"
REPORT = ROOT / "reports/phishpedia_financial_extraction.json"

BRANDS = {"PayPal Inc.", "Chase Personal Banking", "Bank of America"}
FIELDS = [
    "url", "label", "brand", "sector", "observed_at",
    "family_id", "source", "source_member",
]


def main():
    if OUTPUT.exists() or REPORT.exists():
        raise FileExistsError("Extraction outputs already exist.")

    rows = []
    errors = []
    encoding_fallbacks = []
    brand_counts = Counter()
    metadata_count = 0

    with zipfile.ZipFile(ARCHIVE) as archive:
        for item in archive.infolist():
            if item.is_dir():
                continue
            if PurePosixPath(item.filename).name.lower() != "info.txt":
                continue

            metadata_count += 1

            try:
                if item.file_size > 16384:
                    raise ValueError("Metadata exceeds 16 KB limit")

                with archive.open(item) as handle:
                    raw = handle.read(16385)

                if len(raw) > 16384:
                    raise ValueError("Metadata exceeds read limit")

                # Parse literal data; never execute it with eval().
                try:
                    text = raw.decode("utf-8-sig")
                except UnicodeDecodeError:
                    if item.filename != "PayPal Inc.+2019-08-01-12`55`57/info.txt":
                        raise
                    text = raw.decode("cp1252")
                    encoding_fallbacks.append({
                        "member": item.filename,
                        "encoding": "cp1252",
                        "reason": "UTF-8 decoding failed; manually inspected",
                    })

                record = ast.literal_eval(text)

                if not isinstance(record, dict):
                    raise ValueError("Expected dictionary metadata")

                brand = record.get("brand")
                if not isinstance(brand, str):
                    raise ValueError("Missing or invalid brand")

                if brand not in BRANDS:
                    continue

                url = record.get("url")
                if not isinstance(url, str):
                    raise ValueError("Missing URL")

                url = url.strip()
                parsed = urlsplit(url)

                if (
                    parsed.scheme not in ("http", "https")
                    or not parsed.hostname
                    or any(char.isspace() for char in url)
                ):
                    raise ValueError("Invalid HTTP/HTTPS URL")

                _ = parsed.port

                rows.append({
                    "url": url,
                    "label": 0,
                    "brand": brand,
                    "sector": record.get("sector", ""),
                    "observed_at": record.get("isotime", ""),
                    "family_id": record.get("family_id", ""),
                    "source": "Phishpedia five-brand phishing collection",
                    "source_member": item.filename,
                })
                brand_counts[brand] += 1

            except (
                ValueError, SyntaxError, UnicodeError,
                RecursionError, zipfile.BadZipFile, RuntimeError
            ) as error:
                errors.append({
                    "member": item.filename,
                    "error_type": type(error).__name__,
                })

    if not rows:
        raise ValueError("No financial-brand records extracted.")

    print("Computing archive hash...", flush=True)
    digest = hashlib.sha256()
    with ARCHIVE.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)

    unique_urls = {row["url"] for row in rows}

    report = {
        "source_page": "https://sites.google.com/view/phishpedia-site/home",
        "archive_name": ARCHIVE.name,
        "archive_sha256": digest.hexdigest(),
        "extracted_at_utc": datetime.now(timezone.utc).isoformat(),
        "metadata_files_seen": metadata_count,
        "financial_records": len(rows),
        "records_by_brand": dict(brand_counts),
        "unique_url_strings": len(unique_urls),
        "duplicate_rows_beyond_first": len(rows) - len(unique_urls),
        "missing_family_id": sum(not row["family_id"] for row in rows),
        "missing_observed_at": sum(not row["observed_at"] for row in rows),
        "encoding_fallbacks": encoding_fallbacks,
        "metadata_error_count": len(errors),
        "metadata_errors": errors,
        "label_basis": "Inherited from source phishing collection",
        "scope": "Historical financial-brand phishing candidates; not UPI",
        "live_urls_visited": False,
        "duplicates_removed": False,
        "cross_dataset_overlap_checked": False,
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.parent.mkdir(parents=True, exist_ok=True)

    with OUTPUT.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    REPORT.write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )

    for key in (
        "metadata_files_seen",
        "financial_records",
        "records_by_brand",
        "unique_url_strings",
        "duplicate_rows_beyond_first",
        "missing_family_id",
        "missing_observed_at",
        "metadata_error_count",
    ):
        print(f"{key}: {report[key]}")

    print("Saved:", OUTPUT)
    print("Saved report:", REPORT)


if __name__ == "__main__":
    main()