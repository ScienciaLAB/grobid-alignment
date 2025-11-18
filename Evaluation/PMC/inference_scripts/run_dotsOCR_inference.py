import json
import os
import csv
import requests
import argparse
from pathlib import Path
from datetime import timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed

# arguments 
parser = argparse.ArgumentParser(description="Batch DotsOCR processor via Modal API")
parser.add_argument("--pdf_folder", type=str,help="Path to folder containing PDF files")
parser.add_argument("--output_dir", type=str, help="Directory to save results")
parser.add_argument("--endpoint", type=str, help="Modal endpoint URL")
parser.add_argument("--csv_output", type=str,  help="Output CSV filename")
parser.add_argument("--prompt_mode", type=str, default="prompt_layout_all_en", help="Prompt mode parameter")
parser.add_argument("--num_threads", type=int, default=64, help="Number of threads")
parser.add_argument("--output_format", type=str, default="json_content", help="Output format (json_content, markdown_content, text_content)")

args = parser.parse_args()

PDF_FOLDER = args.pdf_folder
MODAL_OUTPUT_DIR = args.output_dir
MODAL_ENDPOINT = args.endpoint
CSV_OUTPUT = args.csv_output
PROMPT_MODE = args.prompt_mode
NUM_THREADS = args.num_threads
OUTPUT_FORMAT = args.output_format

os.makedirs(MODAL_OUTPUT_DIR, exist_ok=True)

def format_seconds(seconds):
    return str(timedelta(seconds=int(seconds)))

def format_usd(amount):
    return f"${amount:,.6f}"

def run_dotsOcr(pdf_path, endpoint, save_dir=MODAL_OUTPUT_DIR, output_format=OUTPUT_FORMAT):
    doc_name = pdf_path.name

    with open(pdf_path, "rb") as f:
        files = {"file": (doc_name, f, "application/pdf")}
        data = {
            "prompt_mode": PROMPT_MODE,
            "num_threads": NUM_THREADS,
            "output_format": output_format
        }

        try:
            response = requests.post(endpoint, files=files, data=data, timeout=1200)
        except Exception as e:
            print(f"Request failed for {doc_name}: {e}")
            return doc_name, 0.0, 0.0, False     

        if response.status_code == 200:
            resp_json = response.json()
            cost_info = resp_json.get("cost_info", {})
            print(cost_info)

            runtime = cost_info.get("duration_seconds", 0.0)
            cost = cost_info.get("cost_usd", 0.0)
            result = resp_json.get("result", {})

            if output_format == "json_content":
                ext = ".json"
            elif output_format in ("markdown_content", "markdown_nohf_content"):
                ext = ".md"
            else:
                ext = ".txt"

            output_file = Path(save_dir) / f"{pdf_path.stem}{ext}"

            # Save output based on type
            if output_format == "json_content":
                with open(output_file, "w", encoding="utf-8") as out_f:
                    json.dump(result, out_f, indent=2)
            else:
                if isinstance(result, (dict, list)):
                    result = json.dumps(result, indent=2)
                with open(output_file, "w", encoding="utf-8") as out_f:
                    out_f.write(result)
            return doc_name, runtime, cost, True     
        else:
            print(f"Modal failed for {doc_name}: {response.text}")
            return doc_name, 0.0, 0.0, False         


pdf_files = sorted(Path(PDF_FOLDER).glob("*.pdf"))
results = []
total_runtime = 0.0
total_cost = 0.0
success_count = 0
PARALLEL_WORKERS = 3 

print(f"\n>>> Processing {len(pdf_files)} documents with {PARALLEL_WORKERS} parallel workers...\n")

with ThreadPoolExecutor(max_workers=PARALLEL_WORKERS) as executor:
    future_map = {executor.submit(run_dotsOcr, pdf, MODAL_ENDPOINT): pdf for pdf in pdf_files}

    for future in as_completed(future_map):
        doc_name, runtime, cost, success = future.result()

        results.append({
            "document": doc_name,
            "modal_runtime_sec": format_seconds(runtime),
            "modal_cost_usd": format_usd(cost),
            "modal_success": success
        })
 
        total_runtime += runtime
        total_cost += cost
        if success:
            success_count += 1


with open(CSV_OUTPUT, "w", newline="", encoding="utf-8") as csvfile:
    fieldnames = ["document", "modal_runtime_sec", "modal_cost_usd", "modal_success"]
    writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
    writer.writeheader()
    for row in results:
        writer.writerow(row)
    
num_docs = len(pdf_files)
avg_runtime = total_runtime / num_docs if num_docs else 0
avg_cost = total_cost / num_docs if num_docs else 0

print(f"\nDotsOCR processing complete! Results saved to {CSV_OUTPUT}")
print(f"Processed {num_docs} documents: {success_count} succeeded, {num_docs - success_count} failed")
print(f"Average runtime per document: {format_seconds(avg_runtime)}")
print(f"Total cost: {format_usd(total_cost)}")
print(f"Average cost per document: {format_usd(avg_cost)}\n")

