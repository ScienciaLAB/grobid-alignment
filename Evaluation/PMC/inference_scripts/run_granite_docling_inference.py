import os
import csv
import json
import requests
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse

# Arguments
parser = argparse.ArgumentParser(
    description="Batch DocLing processor with header cost extraction"
)
parser.add_argument(
    "--pdf_folder", type=str, required=True, help="Folder with PDF files"
)
parser.add_argument(
    "--output_dir", type=str, required=True, help="Directory to save JSON outputs"
)
parser.add_argument("--endpoint", type=str, required=True, help="DocLing endpoint URL")
parser.add_argument("--csv_output", type=str, required=True, help="Output CSV filename")
parser.add_argument(
    "--num_threads", type=int, default=3, help="Number of parallel threads"
)
args = parser.parse_args()

PDF_FOLDER = args.pdf_folder
OUTPUT_DIR = args.output_dir
ENDPOINT = args.endpoint
CSV_OUTPUT = args.csv_output
NUM_THREADS = args.num_threads

os.makedirs(OUTPUT_DIR, exist_ok=True)


# Helpers
def format_seconds(seconds):
    return str(timedelta(seconds=int(float(seconds))))


def format_usd(amount):
    return f"${float(amount):,.6f}"


def load_processed_documents(csv_path):
    """Load already processed files from CSV to resume"""
    processed = set()
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                processed.add(row["document"])
    return processed


def append_to_csv(csv_path, row, fieldnames):
    """Append a single row to CSV safely"""
    file_exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


# Inference function
def run_docling(pdf_path):
    doc_name = pdf_path.name
    output_file = Path(OUTPUT_DIR) / f"{pdf_path.stem}.json"

    if output_file.exists():
        # Testing if the output JSON file is valid and not empty or corrputed
        try:
            with open(output_file, "r", encoding="utf-8") as f:
                json.load(f)
        except Exception as e:
            print(f"Failed to load existing JSON for {doc_name}: {e}")

        return doc_name, 0.0, 0.0, True

    try:
        with open(pdf_path, "rb") as f:
            files = {"files": (doc_name, f, "application/pdf")}
            data = {
                "image_export_mode": "placeholder",
                "to_formats": "json",
                "do_ocr": "true",
                "vlm_pipeline_model": "granite_docling",
            }
            response = requests.post(ENDPOINT, files=files, data=data, timeout=1200)

        if response.status_code == 200:
            resp_json = response.json()
            duration = float(response.headers.get("X-Docling-Compute-Time", 0.0))
            cost = float(response.headers.get("X-Docling-Approx-Cost-USD", 0.0))

            # Save JSON immediately
            with open(output_file, "w", encoding="utf-8") as out_f:
                json.dump(resp_json, out_f, ensure_ascii=False, indent=2)

            return doc_name, duration, cost, True
        else:
            print(f"DocLing failed for {doc_name}: {response.text}")
            return doc_name, 0.0, 0.0, False
    except Exception as e:
        print(f"Request failed for {doc_name}: {e}")
        return doc_name, 0.0, 0.0, False


# Batch processing
pdf_files = sorted(Path(PDF_FOLDER).glob("*.pdf"))
processed_files = load_processed_documents(CSV_OUTPUT)
to_process = [pdf for pdf in pdf_files if pdf.name not in processed_files]
num_docs = len(to_process)

print(f"\n>>> Processing {num_docs} documents with {NUM_THREADS} threads...\n")

fieldnames = ["document", "docling_runtime_sec", "docling_cost_usd", "docling_success"]

total_runtime = 0.0
total_cost = 0.0
success_count = 0

with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
    future_map = {executor.submit(run_docling, pdf): pdf for pdf in to_process}

    for future in as_completed(future_map):
        doc_name, runtime, cost, success = future.result()

        row = {
            "document": doc_name,
            "docling_runtime_sec": format_seconds(runtime),
            "docling_cost_usd": format_usd(cost),
            "docling_success": success,
        }
        # Append to CSV only if success
        if success:
            append_to_csv(CSV_OUTPUT, row, fieldnames)

        total_runtime += runtime
        total_cost += cost
        if success:
            success_count += 1


print(f"\nDocLing processing complete! Results saved to {CSV_OUTPUT}")
print(
    f"Processed {num_docs} documents: {success_count} succeeded, {num_docs - success_count} failed"
)
avg_runtime = total_runtime / num_docs if num_docs else 0
avg_cost = total_cost / num_docs if num_docs else 0
print(f"Average runtime per document: {format_seconds(avg_runtime)}")
print(f"Total cost: {format_usd(total_cost)}")
print(f"Average cost per document: {format_usd(avg_cost)}\n")
