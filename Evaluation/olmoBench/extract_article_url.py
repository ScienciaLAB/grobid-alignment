import json
import csv
import os
from urllib.parse import urlparse

BASE_PATH = "../olmOCR-bench-data/bench_data"

TARGET_SUBSETS = [
    "arxiv_math",
    "headers_footers",
    "long_tiny_text",
    "multi_column",
    "table_tests"
]

seen_urls = set()
articles = []

for subset in TARGET_SUBSETS:
    file_path = os.path.join(BASE_PATH, f"{subset}.jsonl")
    if not os.path.exists(file_path):
        print(f" Missing file: {file_path}")
        continue

    print(f" Reading {subset}.jsonl ...")
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            try:
                entry = json.loads(line)
            except json.JSONDecodeError:
                continue

            url = entry.get("url") or entry.get("pdf_url")
            if not url or url in seen_urls:
                continue

            seen_urls.add(url)

            parsed = urlparse(url)
            filename = os.path.basename(parsed.path)
            title = filename.replace(".pdf", "").replace("_", " ").strip()

            articles.append({
                "subset": subset,
                "title": title,
                "url": url
            })

print(f"\n Extracted {len(articles)} unique articles.")

output_csv = "olmocr_articles_urls.csv"
with open(output_csv, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["subset", "title", "url"])
    writer.writeheader()
    writer.writerows(articles)

print(f"Clean article list saved to: {output_csv}")
