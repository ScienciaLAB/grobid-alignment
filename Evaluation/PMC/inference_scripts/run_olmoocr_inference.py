import os
import csv
import json
import requests
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse


# arguments
parser = argparse.ArgumentParser(description="Batch OlmoOCR processor")
parser.add_argument("--pdf_folder", type=str, help="Path to folder containing PDF files")
parser.add_argument("--output_dir", type=str, help="Directory to save MD outputs")
parser.add_argument("--endpoint", type=str, help="OlmoOCR endpoint URL")
parser.add_argument("--csv_output", type=str, help="Output CSV filename")
parser.add_argument("--num_threads", type=int, default=3, help="Number of parallel threads")

args = parser.parse_args()

PDF_FOLDER = args.pdf_folder
OUTPUT_DIR = args.output_dir
ENDPOINT = args.endpoint
CSV_OUTPUT = args.csv_output
NUM_THREADS = args.num_threads

os.makedirs(OUTPUT_DIR, exist_ok=True)


def format_seconds(seconds):
    return str(timedelta(seconds=int(seconds)))

def format_usd(amount):
    return f"${amount:,.6f}"

def run_olmocr(pdf_path, endpoint=ENDPOINT, save_dir=OUTPUT_DIR):
    doc_name = pdf_path.name
    output_file = Path(save_dir) / f"{pdf_path.stem}.md"

    try:
        with open(pdf_path, "rb") as f:
            files = {"file": (doc_name, f, "application/pdf")}
            response = requests.post(endpoint, files=files, timeout=1200)

        if response.status_code == 200:
            resp_json = response.json()
            result_text = resp_json.get("result", "")
            cost_info = resp_json.get("cost_info", {})
            runtime = cost_info.get("duration_seconds", 0.0)
            cost = cost_info.get("cost_usd", 0.0)

            # Save MD output
            with open(output_file, "w", encoding="utf-8") as out_f:
                out_f.write(result_text)

            return doc_name, runtime, cost, True
        else:
            print(f"OlmoOCR failed for {doc_name}: {response.text}")
            return doc_name, 0.0, 0.0, False
    except Exception as e:
        print(f"Request failed for {doc_name}: {e}")
        return doc_name, 0.0, 0.0, False


pdf_files = sorted(Path(PDF_FOLDER).glob("*.pdf"))
results = []
total_runtime = 0.0
total_cost = 0.0
success_count = 0

print(f"\n>>> Processing {len(pdf_files)} documents with {NUM_THREADS} parallel threads...\n")

with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
    future_map = {executor.submit(run_olmocr, pdf): pdf for pdf in pdf_files}
    for future in as_completed(future_map):
        doc_name, runtime, cost, success = future.result()
        results.append({
            "document": doc_name,
            "olmocr_runtime_sec": format_seconds(runtime),
            "olmocr_cost_usd": format_usd(cost),
            "olmocr_success": success
        })
        total_runtime += runtime
        total_cost += cost
        if success:
            success_count += 1


with open(CSV_OUTPUT, "w", newline="", encoding="utf-8") as csvfile:
    fieldnames = ["document", "olmocr_runtime_sec", "olmocr_cost_usd", "olmocr_success"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    for row in results:
        writer.writerow(row)

num_docs = len(pdf_files)
avg_runtime = total_runtime / num_docs if num_docs else 0
avg_cost = total_cost / num_docs if num_docs else 0

print(f"\nOlmoOCR processing complete! Results saved to {CSV_OUTPUT}")
print(f"Processed {num_docs} documents: {success_count} succeeded, {num_docs - success_count} failed")
print(f"Average runtime per document: {format_seconds(avg_runtime)}")
print(f"Total cost: {format_usd(total_cost)}")
print(f"Average cost per document: {format_usd(avg_cost)}\n")
