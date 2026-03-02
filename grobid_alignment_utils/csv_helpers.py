import csv
import os


def load_processed_documents(csv_path):
    """Load already processed PDFs from CSV to allow resumable processing."""
    processed = set()
    if os.path.exists(csv_path):
        with open(csv_path, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                processed.add(row["document"])
    return processed


def append_to_csv(csv_path, row, fieldnames):
    """Append a single row to CSV safely, creating header if needed."""
    file_exists = os.path.exists(csv_path)
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        if not file_exists:
            writer.writeheader()
        writer.writerow(row)
