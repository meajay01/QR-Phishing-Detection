import csv
import json
from pathlib import Path

from split_dataset import get_domain_group

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "datasets/processed"
REPORT = ROOT / "reports/phishpedia_overlap.json"


def main():
    candidates = {}

    with (DATA / "phishpedia_financial_unique.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        for line, row in enumerate(csv.DictReader(handle), start=2):
            url = row["url"].strip()

            if not url or row["label"] != "0":
                raise ValueError(f"Invalid candidate at line {line}")

            if url in candidates:
                raise ValueError("Duplicate candidate URL")

            candidates[url] = get_domain_group(url)

    if not candidates:
        raise ValueError("Candidate dataset is empty")

    candidate_urls = set(candidates)
    candidate_domains = set(candidates.values())

    all_existing_urls = set()
    all_existing_domains = set()
    results = {}

    for prefix in ("", "deepurlbench_"):
        for split in ("train", "validation", "test"):
            filename = f"{prefix}{split}.csv"
            urls = set()
            domains = set()
            benign_urls = set()

            with (DATA / filename).open(
                encoding="utf-8", newline=""
            ) as handle:
                reader = csv.DictReader(handle)

                if not {"url", "label"}.issubset(reader.fieldnames or []):
                    raise ValueError(f"Missing columns: {filename}")

                for row in reader:
                    url = row["url"].strip()

                    if not url or row["label"] not in ("0", "1"):
                        raise ValueError(f"Invalid row in {filename}")

                    urls.add(url)
                    domains.add(get_domain_group(url))

                    if row["label"] == "1":
                        benign_urls.add(url)

            results[filename] = {
                "exact_url_matches": len(candidate_urls & urls),
                "shared_domain_groups": len(candidate_domains & domains),
                "candidate_urls_on_shared_domains": sum(
                    group in domains for group in candidates.values()
                ),
                "exact_urls_labelled_benign_in_existing_split": len(
                    candidate_urls & benign_urls
                ),
            }

            all_existing_urls.update(urls)
            all_existing_domains.update(domains)
            print("Checked:", filename, flush=True)

    report = {
        "candidate_unique_urls": len(candidates),
        "candidate_domain_groups": len(candidate_domains),
        "per_existing_split": results,
        "exact_url_matches_across_any_existing_split": len(
            candidate_urls & all_existing_urls
        ),
        "candidate_urls_on_any_existing_domain": sum(
            group in all_existing_domains
            for group in candidates.values()
        ),
        "candidate_urls_on_new_domains": sum(
            group not in all_existing_domains
            for group in candidates.values()
        ),
        "new_domain_groups": len(
            candidate_domains - all_existing_domains
        ),
        "grouping": "Reuse split_dataset.get_domain_group",
        "scope": "Overlap and label-disagreement audit only",
        "family_overlap_across_sources_checked": False,
        "model_evaluation_performed": False,
    }

    REPORT.parent.mkdir(parents=True, exist_ok=True)
    REPORT.write_text(
        json.dumps(report, indent=2) + "\n",
        encoding="utf-8",
    )

    print("\n" + json.dumps(report, indent=2))
    print("\nSaved report:", REPORT)


if __name__ == "__main__":
    main()