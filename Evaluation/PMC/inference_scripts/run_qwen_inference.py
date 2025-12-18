import os
import csv
import requests
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import argparse


parser = argparse.ArgumentParser(description="Batch Qwen PDF extractor")
parser.add_argument(
    "--pdf_folder", type=str, required=True, help="Path to folder containing PDF files"
)
parser.add_argument(
    "--output_dir", type=str, required=True, help="Directory to save MD outputs"
)
parser.add_argument(
    "--endpoint", type=str, required=True, help="Qwen PDF extraction endpoint URL"
)
parser.add_argument("--csv_output", type=str, required=True, help="Output CSV filename")
parser.add_argument(
    "--num_threads", type=int, default=3, help="Number of parallel threads"
)

args = parser.parse_args()

PDF_FOLDER = Path(args.pdf_folder)
OUTPUT_DIR = Path(args.output_dir)
ENDPOINT = args.endpoint
CSV_OUTPUT = args.csv_output
NUM_THREADS = args.num_threads

os.makedirs(OUTPUT_DIR, exist_ok=True)


def format_seconds(seconds):
    return str(timedelta(seconds=int(seconds)))


def format_usd(amount):
    return f"${amount:,.6f}"


def run_qwen(pdf_path, endpoint=ENDPOINT, save_dir=OUTPUT_DIR):
    doc_name = pdf_path.name
    output_file = save_dir / f"{pdf_path.stem}.md"

    try:
        with open(pdf_path, "rb") as f:
            files = {"pdf": (doc_name, f, "application/pdf")}
            data = {"dpi": "150"}  # Optional client override
            response = requests.post(endpoint, files=files, data=data, timeout=1200)

        if response.status_code != 200:
            print(f"Qwen failed for {doc_name}: {response.text}")
            return doc_name, 0.0, 0.0, False

        resp_json = response.json()

        # Text
        combined = resp_json.get("combined_text", "")
        if not combined:
            print(f"⚠️ No text extracted for {doc_name}")

        # Cost info
        cost_info = resp_json.get("cost_info", {})
        runtime = cost_info.get("duration_seconds", 0.0)
        cost = cost_info.get("cost_usd", 0.0)

        # Save Markdown output
        with open(output_file, "w", encoding="utf-8") as out_f:
            out_f.write(combined)

        return doc_name, runtime, cost, True

    except Exception as e:
        print(f"Request failed for {doc_name}: {e}")
        return doc_name, 0.0, 0.0, False


pdf_files = sorted(PDF_FOLDER.glob("*.pdf"))
results = []
total_runtime = 0.0
total_cost = 0.0
success_count = 0

print(f"\n>>> Processing {len(pdf_files)} PDFs using {NUM_THREADS} threads...\n")

with ThreadPoolExecutor(max_workers=NUM_THREADS) as executor:
    futures = {executor.submit(run_qwen, pdf): pdf for pdf in pdf_files}

    for future in as_completed(futures):
        doc_name, runtime, cost, success = future.result()

        results.append(
            {
                "document": doc_name,
                "qwen_runtime_sec": format_seconds(runtime),
                "qwen_cost_usd": format_usd(cost),
                "success": success,
            }
        )

        total_runtime += runtime
        total_cost += cost
        if success:
            success_count += 1


with open(CSV_OUTPUT, "w", newline="", encoding="utf-8") as csvfile:
    fieldnames = ["document", "qwen_runtime_sec", "qwen_cost_usd", "success"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    for row in results:
        writer.writerow(row)

num_docs = len(pdf_files)
avg_runtime = total_runtime / num_docs if num_docs else 0
avg_cost = total_cost / num_docs if num_docs else 0

print("\n✔️ Qwen batch processing complete.")
print(f"Documents: {num_docs}")
print(f"Success:   {success_count}")
print(f"Failed:    {num_docs - success_count}")
print(f"Avg runtime per doc: {format_seconds(avg_runtime)}")
print(f"Total cost:          {format_usd(total_cost)}")
print(f"Avg cost per doc:    {format_usd(avg_cost)}")
print(f"CSV saved to:        {CSV_OUTPUT}")
print(f"MD files saved to:   {OUTPUT_DIR}\n")
