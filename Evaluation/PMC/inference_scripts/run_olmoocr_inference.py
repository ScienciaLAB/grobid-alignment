import os
import csv
import requests
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse


# Arguments
parser = argparse.ArgumentParser(description="Batch OlmoOCR processor (resumable)")
parser.add_argument(
    "--pdf_folder", type=str, required=True, help="Path to folder containing PDF files"
)
parser.add_argument(
    "--output_dir", type=str, required=True, help="Directory to save MD outputs"
)
parser.add_argument("--endpoint", type=str, required=True, help="OlmoOCR endpoint URL")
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
    """Loads list of already processed documents to resume cleanly."""
    processed = set()
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                processed.add(row["document"])
    return processed


def append_to_csv(csv_path, row, fieldnames):
    """Appends a row safely to the CSV, creating header if needed."""
    file_exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)


# Inference function
def run_olmocr(pdf_path):
    doc_name = pdf_path.name
    output_file = Path(OUTPUT_DIR) / f"{pdf_path.stem}.md"

    # Resumable: skip if output file already exists and is valid
    if output_file.exists():
        try:
            with open(output_file, "r", encoding="utf-8") as f:
                _ = f.read()
            return doc_name, 0.0, 0.0, True
        except Exception as e:
            print(
                f"Warning: Output file {output_file} exists but could not be read ({e}). Reprocessing."
            )

    try:
        with open(pdf_path, "rb") as f:
            files = {"file": (doc_name, f, "application/pdf")}
            response = requests.post(ENDPOINT, files=files, timeout=1200)

        if response.status_code == 200:
            resp_json = response.json()
            text = resp_json.get("result", "")
            cost_info = resp_json.get("cost_info", {})
            runtime = float(cost_info.get("duration_seconds", 0.0))
            cost = float(cost_info.get("cost_usd", 0.0))

            # Save Markdown file
            with open(output_file, "w", encoding="utf-8") as out_f:
                out_f.write(text)

            return doc_name, runtime, cost, True

        else:
            print(f"OlmoOCR failed for {doc_name}: {response.text}")
            return doc_name, 0.0, 0.0, False

    except Exception as e:
        print(f"Request failed for {doc_name}: {e}")
        return doc_name, 0.0, 0.0, False


# Batch processing (resumable)
pdf_files = sorted(Path(PDF_FOLDER).glob("*.pdf"))
processed_files = load_processed_documents(CSV_OUTPUT)

to_process = [pdf for pdf in pdf_files if pdf.name not in processed_files]
num_docs = len(to_process)

print(f"\n>>> Processing {num_docs} documents with {NUM_THREADS} threads...\n")

fieldnames = ["document", "olmocr_runtime_sec", "olmocr_cost_usd", "olmocr_success"]

total_runtime = 0.0
total_cost = 0.0
success_count = 0


with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
    future_map = {executor.submit(run_olmocr, pdf): pdf for pdf in to_process}

    for future in as_completed(future_map):
        doc_name, runtime, cost, success = future.result()

        # Only record successful results
        if success:
            row = {
                "document": doc_name,
                "olmocr_runtime_sec": format_seconds(runtime),
                "olmocr_cost_usd": format_usd(cost),
                "olmocr_success": success,
            }
            append_to_csv(CSV_OUTPUT, row, fieldnames)

        total_runtime += runtime
        total_cost += cost
        if success:
            success_count += 1


print(f"\nOlmoOCR processing complete! Results saved to {CSV_OUTPUT}")
print(
    f"Processed {num_docs} documents: {success_count} succeeded, {num_docs - success_count} failed"
)

avg_runtime = total_runtime / num_docs if num_docs else 0
avg_cost = total_cost / num_docs if num_docs else 0

print(f"Average runtime per document: {format_seconds(avg_runtime)}")
print(f"Total cost: {format_usd(total_cost)}")
print(f"Average cost per document: {format_usd(avg_cost)}\n")
