import csv
import subprocess
import time
from pathlib import Path
from datetime import timedelta
import argparse
import os


os.environ["OCR_ENGINE"] = "None"
os.environ["TORCH_DEVICE"] = "cpu"

# ARGUMENTS
parser = argparse.ArgumentParser(description="Marker batch inference")
parser.add_argument("--pdf_folder", required=True, help="Folder containing PDF files")
parser.add_argument(
    "--output_dir", required=True, help="Directory to save Marker outputs"
)
parser.add_argument("--csv_output", required=True, help="CSV file to track progress")
parser.add_argument("--output_format", default="markdown", choices=["markdown", "json"])
parser.add_argument(
    "--chunk_size", type=int, default=20, help="Number of PDFs per Marker process"
)
parser.add_argument(
    "--marker_workers", type=int, default=2, help="Internal Marker workers per process"
)
args = parser.parse_args()

PDF_FOLDER = Path(args.pdf_folder)
OUTPUT_DIR = Path(args.output_dir)
CSV_OUTPUT = Path(args.csv_output)
CHUNK_SIZE = args.chunk_size
MARKER_WORKERS = args.marker_workers

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def format_seconds(seconds):
    return str(timedelta(seconds=int(seconds)))


def load_processed(csv_path):
    processed = set()
    if csv_path.exists():
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                processed.add(row["document"])
    return processed


def append_csv(csv_path, row, fieldnames):
    write_header = not csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if write_header:
            writer.writeheader()
        writer.writerow(row)


pdfs = sorted(PDF_FOLDER.glob("*.pdf"))
done = load_processed(CSV_OUTPUT)
pending = [p for p in pdfs if p.name not in done]

print("\n>>> Marker batch starting")
print(f"Total PDFs: {len(pdfs)}")
print(f"Already processed: {len(done)}")
print(f"To process now: {len(pending)}")
print(f"Chunk size: {CHUNK_SIZE}\n")


fieldnames = ["document", "marker_runtime", "success"]
total_runtime = 0.0
success_count = 0

# Process PDFs in chunks
for i in range(0, len(pending), CHUNK_SIZE):
    batch = pending[i : i + CHUNK_SIZE]
    print(
        f"\nProcessing chunk {i // CHUNK_SIZE + 1} / {((len(pending) - 1) // CHUNK_SIZE) + 1} (size {len(batch)})"
    )

    # Prepare temporary folder with PDFs for chunk
    temp_input_dir = OUTPUT_DIR / f"chunk_{i // CHUNK_SIZE + 1}_input"
    temp_input_dir.mkdir(exist_ok=True)
    for pdf in batch:
        dest = temp_input_dir / pdf.name
        if not dest.exists():
            dest.write_bytes(pdf.read_bytes())

    # Run Marker once for the whole chunk
    cmd = [
        "marker",
        str(temp_input_dir),
        "--output_dir",
        str(OUTPUT_DIR),
        "--output_format",
        args.output_format,
    ]
    start = time.time()
    try:
        subprocess.run(cmd, check=True)
        runtime = time.time() - start
        # Mark all PDFs in this chunk as success
        for pdf in batch:
            row = {
                "document": pdf.name,
                "marker_runtime": format_seconds(runtime),
                "success": True,
            }
            append_csv(CSV_OUTPUT, row, fieldnames)
            total_runtime += runtime
            success_count += 1
    except subprocess.CalledProcessError as e:
        print(f"[FAILED] chunk {i // CHUNK_SIZE + 1}")
        print(e)

print("\n>>> Marker batch finished")
print(f"Processed this run: {len(pending)}")
print(f"Successful: {success_count}")
print(f"Failed: {len(pending) - success_count}")
if success_count:
    print(f"Average runtime per PDF: {format_seconds(total_runtime / success_count)}")
    print(f"Total runtime: {format_seconds(total_runtime)}")
