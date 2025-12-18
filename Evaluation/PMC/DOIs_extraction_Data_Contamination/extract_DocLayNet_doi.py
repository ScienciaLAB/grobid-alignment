import os
import json
import re
import csv
from collections import defaultdict


DOCLAYNET_ROOT = "DocLayNet"
DOCLAYNET_EXTRA="DocLayNet_extra"
COCO_DIR = os.path.join(DOCLAYNET_ROOT, "COCO")
JSON_DIR = os.path.join(DOCLAYNET_EXTRA, "JSON")
OUTPUT_CSV = "doclaynet_dois.csv"
#only focuses on train split
TRAIN_COCO = os.path.join(COCO_DIR, "train.json")


# DOI Regex
DOI_REGEX = re.compile(
    r'\b10\.\d{4,9}/[-._;()/:A-Z0-9]+\b',
    re.IGNORECASE
)

# Select only pages with doc_category as scientific_articles
scientific_pages = set()

with open(TRAIN_COCO, "r", encoding="utf-8") as f:
    coco = json.load(f)

for img in coco.get("images", []):
    if img.get("doc_category") == "scientific_articles":
        page_hash = img["file_name"].replace(".png", "")
        scientific_pages.add(page_hash)

print(f"Scientific pages in TRAIN split: {len(scientific_pages)}")

# Groups all pages by original PDF filename
pdf_pages = defaultdict(list)
missing_json = 0

for page_hash in scientific_pages:
    json_path = os.path.join(JSON_DIR, f"{page_hash}.json")
    if not os.path.exists(json_path):
        missing_json += 1
        continue

    with open(json_path, "r", encoding="utf-8") as f:
        page = json.load(f)

    meta = page.get("metadata", {})
    pdf_name = meta.get("original_filename")
    page_no = meta.get("page_no")

    if not pdf_name:
        continue

    texts = [
        cell.get("text", "")
        for cell in page.get("cells", [])
        if cell.get("text")
    ]

    full_text = " ".join(texts)

    pdf_pages[pdf_name].append({
        "page_no": page_no,
        "text": full_text
    })

print(f"Unique scientific PDFs: {len(pdf_pages)}")
print(f"Missing JSON pages: {missing_json}")

# Extract DOIs per PDF
rows = []
seen = set()

for pdf_name, pages in pdf_pages.items():
    for page in pages:
        page_no = page["page_no"]
        text = page["text"]

        for doi in DOI_REGEX.findall(text):
            doi = doi.lower().rstrip(".")

            key = (pdf_name, doi)
            if key in seen:
                continue

            seen.add(key)
            rows.append({
                "pdf_filename": pdf_name,
                "extracted_dois": doi,
                "page_no": page_no
            })

print(f"Unique DOIs extracted: {len(rows)}")


with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(
        f,
        fieldnames=["pdf_filename", "extracted_dois", "page_no"]
    )
    writer.writeheader()
    writer.writerows(rows)

print(f"CSV saved as: {OUTPUT_CSV}")
