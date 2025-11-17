import os
import csv
import json
import requests
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse

# -------------------------------
# Arguments
# -------------------------------
parser = argparse.ArgumentParser(description="Batch DocLing processor with header cost extraction")
parser.add_argument("--pdf_folder", type=str, required=True, help="Folder with PDF files")
parser.add_argument("--output_dir", type=str, required=True, help="Directory to save outputs")
parser.add_argument("--endpoint", type=str, required=True, help="DocLing endpoint URL")
parser.add_argument("--csv_output", type=str, required=True, help="Output CSV filename")
parser.add_argument("--num_threads", type=int, default=3, help="Number of parallel threads")
args = parser.parse_args()

PDF_FOLDER = args.pdf_folder
OUTPUT_DIR = args.output_dir
ENDPOINT = args.endpoint
CSV_OUTPUT = args.csv_output
NUM_THREADS = args.num_threads

os.makedirs(OUTPUT_DIR, exist_ok=True)

# -------------------------------
# Helpers
# -------------------------------
def format_seconds(seconds):
    return str(timedelta(seconds=int(float(seconds))))

def format_usd(amount):
    return f"${float(amount):,.6f}"

# -------------------------------
# Inference function
# -------------------------------
def run_docling(pdf_path, endpoint=ENDPOINT, save_dir=OUTPUT_DIR):
    doc_name = pdf_path.name
    output_file = Path(save_dir) / f"{pdf_path.stem}.json"

    try:
        with open(pdf_path, "rb") as f:
            files = {"files": (doc_name, f, "application/pdf")}
            data = {
                "image_export_mode": "placeholder",
                "to_formats": "json",
                "do_ocr": "true",
                "vlm_pipeline_model": "granite_docling"
            }

            response = requests.post(endpoint, files=files, data=data, timeout=1200)

        if response.status_code == 200:
            resp_json = response.json()

            # Extract cost and runtime from headers
            duration = float(response.headers.get("X-Docling-Compute-Time", 0.0))
            cost = float(response.headers.get("X-Docling-Approx-Cost-USD", 0.0))

            # Save JSON output
            with open(output_file, "w", encoding="utf-8") as out_f:
                json.dump(resp_json, out_f, ensure_ascii=False, indent=2)

            return doc_name, duration, cost, True
        else:
            print(f"DocLing failed for {doc_name}: {response.text}")
            return doc_name, 0.0, 0.0, False

    except Exception as e:
        print(f"Request failed for {doc_name}: {e}")
        return doc_name, 0.0, 0.0, False

# -------------------------------
# Batch processing
# -------------------------------
pdf_files = sorted(Path(PDF_FOLDER).glob("*.pdf"))
results = []
total_runtime = 0.0
total_cost = 0.0
success_count = 0

print(f"\n>>> Processing {len(pdf_files)} documents with {NUM_THREADS} threads...\n")

with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
    future_map = {executor.submit(run_docling, pdf): pdf for pdf in pdf_files}
    for future in as_completed(future_map):
        doc_name, runtime, cost, success = future.result()
        results.append({
            "document": doc_name,
            "docling_runtime_sec": format_seconds(runtime),
            "docling_cost_usd": format_usd(cost),
            "docling_success": success
        })
        total_runtime += runtime
        total_cost += cost
        if success:
            success_count += 1

# -------------------------------
# Save CSV
# -------------------------------
with open(CSV_OUTPUT, "w", newline="", encoding="utf-8") as csvfile:
    fieldnames = ["document", "docling_runtime_sec", "docling_cost_usd", "docling_success"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    for row in results:
        writer.writerow(row)

# -------------------------------
# Summary
# -------------------------------
num_docs = len(pdf_files)
avg_runtime = total_runtime / num_docs if num_docs else 0
avg_cost = total_cost / num_docs if num_docs else 0

print(f"\nDocLing processing complete! Results saved to {CSV_OUTPUT}")
print(f"Processed {num_docs} documents: {success_count} succeeded, {num_docs - success_count} failed")
print(f"Average runtime per document: {format_seconds(avg_runtime)}")
print(f"Total cost: {format_usd(total_cost)}")
print(f"Average cost per document: {format_usd(avg_cost)}\n")
