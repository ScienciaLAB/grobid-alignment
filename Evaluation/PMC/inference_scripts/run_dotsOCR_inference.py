import json
import os
import csv
import requests
import argparse
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

# Arguments
parser = argparse.ArgumentParser(description="Resumable Batch DotsOCR Processor")
parser.add_argument(
    "--pdf_folder", type=str, required=True, help="Folder with PDF files"
)
parser.add_argument(
    "--output_dir", type=str, required=True, help="Directory to save outputs"
)
parser.add_argument("--endpoint", type=str, required=True, help="DotsOCR endpoint URL")
parser.add_argument("--csv_output", type=str, required=True, help="Output CSV filename")
parser.add_argument(
    "--prompt_mode",
    type=str,
    default="prompt_layout_all_en",
    help="Prompt mode parameter",
)
parser.add_argument(
    "--num_threads", type=int, default=8, help="DotsOCR internal threads per PDF"
)
parser.add_argument(
    "--threads", type=int, default=4, help="Local parallel threads for processing PDFs"
)
parser.add_argument(
    "--output_format",
    type=str,
    default="json_content",
    help="Output: json_content, markdown_content, text_content",
)
args = parser.parse_args()

PDF_FOLDER = args.pdf_folder
OUTPUT_DIR = args.output_dir
ENDPOINT = args.endpoint
CSV_OUTPUT = args.csv_output
PROMPT_MODE = args.prompt_mode
NUM_THREADS = args.num_threads  # for DotsOCR endpoint
LOCAL_THREADS = args.threads  # for local parallel processing
OUTPUT_FORMAT = args.output_format

os.makedirs(OUTPUT_DIR, exist_ok=True)


# Helpers
def format_seconds(seconds):
    return str(timedelta(seconds=int(float(seconds))))


def format_usd(amount):
    return f"${float(amount):,.6f}"


def load_processed_documents(csv_path):
    """Load already processed PDFs from CSV to allow resumable processing"""
    processed = set()
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if row.get("modal_success", "").lower() == "true":
                    processed.add(row["document"])
    return processed


def append_to_csv(csv_path, row, fieldnames):
    """Append a single successful row to CSV safely"""
    exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not exists:
            writer.writeheader()
        writer.writerow(row)


# DotsOCR inference
def run_dotsocr(pdf_path):
    doc_name = pdf_path.name

    # Determine output extension
    if OUTPUT_FORMAT == "json_content":
        ext = ".json"
    elif OUTPUT_FORMAT in ("markdown_content", "markdown_nohf_content"):
        ext = ".md"
    else:
        ext = ".txt"

    output_file = Path(OUTPUT_DIR) / f"{pdf_path.stem}{ext}"

    # Skip if output already exists
    if output_file.exists():
        print(f"[SKIP] {doc_name} (output exists)")
        return doc_name, 0.0, 0.0, True

    try:
        with open(pdf_path, "rb") as f:
            files = {"file": (doc_name, f, "application/pdf")}
            data = {
                "prompt_mode": PROMPT_MODE,
                "num_threads": NUM_THREADS,
                "output_format": OUTPUT_FORMAT,
            }

            response = requests.post(ENDPOINT, files=files, data=data, timeout=1200)

        if response.status_code != 200:
            print(f"DotsOCR failed for {doc_name}: {response.text}")
            return doc_name, 0.0, 0.0, False

        resp_json = response.json()
        cost_info = resp_json.get("cost_info", {})
        runtime = float(cost_info.get("duration_seconds", 0.0))
        cost = float(cost_info.get("cost_usd", 0.0))
        result = resp_json.get("result", {})

        # Save the output immediately
        if OUTPUT_FORMAT == "json_content":
            with open(output_file, "w", encoding="utf-8") as out_f:
                json.dump(result, out_f, indent=2)
        else:
            if isinstance(result, (dict, list)):
                result = json.dumps(result, indent=2)
            with open(output_file, "w", encoding="utf-8") as out_f:
                out_f.write(result)

        return doc_name, runtime, cost, True

    except Exception as e:
        print(f"Request error for {doc_name}: {e}")
        return doc_name, 0.0, 0.0, False


# Batch processing logic
pdf_files = sorted(Path(PDF_FOLDER).glob("*.pdf"))
processed_files = load_processed_documents(CSV_OUTPUT)
to_process = [pdf for pdf in pdf_files if pdf.name not in processed_files]
num_docs = len(to_process)

print(f"\n>>> Processing {num_docs} documents with {LOCAL_THREADS} local threads...\n")

fieldnames = ["document", "modal_runtime_sec", "modal_cost_usd", "modal_success"]

total_runtime = 0.0
total_cost = 0.0
success_count = 0

with ThreadPoolExecutor(max_workers=LOCAL_THREADS) as executor:
    future_map = {executor.submit(run_dotsocr, pdf): pdf for pdf in to_process}

    for future in as_completed(future_map):
        doc_name, runtime, cost, success = future.result()

        row = {
            "document": doc_name,
            "modal_runtime_sec": format_seconds(runtime),
            "modal_cost_usd": format_usd(cost),
            "modal_success": success,
        }
        # Append to CSV only if successful
        if success:
            append_to_csv(CSV_OUTPUT, row, fieldnames)

        total_runtime += runtime
        total_cost += cost
        if success:
            success_count += 1

avg_runtime = total_runtime / num_docs if num_docs else 0
avg_cost = total_cost / num_docs if num_docs else 0

print(f"\nDotsOCR processing complete! CSV saved to: {CSV_OUTPUT}")
print(
    f"Processed {num_docs} documents: {success_count} succeeded, {num_docs - success_count} failed"
)
print(f"Average runtime: {format_seconds(avg_runtime)}")
print(f"Total cost: {format_usd(total_cost)}")
print(f"Average cost per document: {format_usd(avg_cost)}\n")
