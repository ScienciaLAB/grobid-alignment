from datasets import load_dataset
import re
from collections import defaultdict
import csv

# DOI regex
DOI_REGEX = re.compile(r"10\.\d{4,9}/[-._;()/:A-Z0-9]+", re.IGNORECASE)


def normalize_doi(raw):
    doi = raw.strip().replace(" ", "")
    doi = doi.replace("\n", "")
    doi = doi.rstrip(".;,)")
    return doi.lower()


def repair_ocr(text):
    text = text.replace("10. ", "10.")
    text = text.replace("10 .", "10.")
    text = re.sub(r"10\.\s+(\d)", r"10.\1", text)
    return text.replace("\n", "")


#  Load dataset
ds = load_dataset("allenai/olmOCR-mix-0225", "00_documents", split="train_s2pdf")

pdf_groups = defaultdict(lambda: {"texts": [], "pages": [], "urls": []})


def get_doc_key(item):
    pid = item["id"]
    if "-" in pid and pid.split("-")[-1].isdigit():
        return "-".join(pid.split("-")[:-1])
    return pid


for item in ds:
    key = get_doc_key(item)

    response = item.get("response", {})
    text = (
        response.get("natural_text", "")
        if isinstance(response, dict)
        else str(response)
    )

    pdf_groups[key]["texts"].append(text)
    pdf_groups[key]["pages"].append(item["page_number"])
    pdf_groups[key]["urls"].append(item["url"])

#  Extraction of DOIs
rows = []
pdf_with_doi = 0

for key, data in pdf_groups.items():
    all_dois = set()

    for text in data["texts"]:
        clean = repair_ocr(text)
        found = DOI_REGEX.findall(clean)
        all_dois.update(normalize_doi(d) for d in found)

    # Count total dois extracted
    if len(all_dois) > 0:
        pdf_with_doi += 1

    rows.append(
        [
            data["urls"][0],
            len(data["pages"]),
            ", ".join(map(str, sorted(data["pages"]))),
            ", ".join(sorted(all_dois)),
        ]
    )

with open("olmocr_dois.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["pdf_url", "num_pages", "pages", "extracted_dois"])
    writer.writerows(rows)

print("Saved: olmocr_dois.csv")
print(f"Total dois extracted: {pdf_with_doi}")
