import argparse
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests

RETRIES = 6
RETRY_BACKOFF = 10  # seconds, multiplied by the attempt number


def process_document(pdf_path, json_dir, output_dir, api_url):
    """
    Sends PDF + Existing JSON to Grobid and saves output
    """
    pdf_name = os.path.basename(pdf_path)
    file_stem = Path(pdf_path).stem

    json_path = os.path.join(json_dir, f"{file_stem}.json")

    typed_areas_param = None

    if os.path.exists(json_path):
        try:
            with open(json_path, "r", encoding="utf-8") as f:
                json_content = json.load(f)
                typed_areas_param = json.dumps(json_content)
        except Exception as e:
            return False, f"Invalid JSON file: {e}"
    else:
        return False, f"Missing JSON file: {json_path}"

    endpoint = f"{api_url.rstrip('/')}/api/processFulltextDocument"

    data = {
        "consolidateHeader": "0",
        "segmentSentences": "0",
        "teiCoordinates": [
            "persName",
            "figure",
            "table",
            "ref",
            "biblStruct",
            "formula",
            "s",
            "note",
            "title",
            "affiliation",
        ],
    }

    if typed_areas_param:
        data["typedAreas"] = typed_areas_param

    #  Send Request to HF space
    # A busy GROBID answers 503 as soon as its worker pool is full, so a run
    # that shares the service with another job needs to back off and retry
    # rather than record the document as failed.
    for attempt in range(RETRIES):
        try:
            with open(pdf_path, "rb") as f:
                files = {"input": (pdf_name, f, "application/pdf")}

                response = requests.post(
                    endpoint,
                    files=files,
                    data=data,
                    headers={"Accept": "application/xml"},
                    timeout=300,  # 5 minute timeout per file
                )

            # Handle Response
            if response.status_code == 200:
                output_file = os.path.join(output_dir, f"{file_stem}.tei.xml")
                with open(output_file, "w", encoding="utf-8") as f:
                    f.write(response.text)
                return True, None

            elif response.status_code == 204:
                return False, "Grobid returned 204 (No content extracted)"
            elif response.status_code in (429, 500, 502, 503, 504):
                error = f"HTTP Error {response.status_code}"
            else:
                return False, f"HTTP Error {response.status_code}"

        except Exception as e:
            error = f"Connection failed: {str(e)}"

        if attempt < RETRIES - 1:
            time.sleep(RETRY_BACKOFF * (attempt + 1))

    return False, f"{error} after {RETRIES} attempts"


def main():
    parser = argparse.ArgumentParser(
        description="Batch process PDFs with pre-prepared Typed Areas JSONs"
    )
    parser.add_argument("pdf_dir", help="Directory containing PDF files")
    parser.add_argument(
        "json_dir", help="Directory containing the READY-TO-GO JSON files"
    )
    parser.add_argument("--url", required=True, help="Your Grobid Server URL")
    parser.add_argument(
        "--output", "-o", default="grobid_xml_results", help="Output directory"
    )
    parser.add_argument(
        "--workers", "-w", type=int, default=4, help="Number of parallel threads"
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Reprocess all files even if output already exists",
    )

    args = parser.parse_args()

    # Create output directory
    os.makedirs(args.output, exist_ok=True)

    # List all PDFs
    pdf_files = sorted(list(Path(args.pdf_dir).glob("*.pdf")))
    print(f"Found {len(pdf_files)} PDFs.")

    # Skip already-processed files unless --force
    if not args.force:
        skipped = []
        remaining = []
        for p in pdf_files:
            if Path(args.output, f"{p.stem}.tei.xml").exists():
                skipped.append(p)
            else:
                remaining.append(p)
        if skipped:
            print(
                f"Skipping {len(skipped)} already-processed files (use --force to reprocess)"
            )
        pdf_files = remaining

    total_files = len(pdf_files)

    if not pdf_files:
        print("Nothing to process.")
        return
    print(f"Reading JSONs from: {args.json_dir}")
    print(f"Sending to: {args.url}")
    print("-" * 50)

    # Process in parallel
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        future_to_file = {
            executor.submit(
                process_document, str(p), args.json_dir, args.output, args.url
            ): p.name
            for p in pdf_files
        }

        completed = 0
        success_count = 0

        for future in as_completed(future_to_file):
            completed += 1
            filename = future_to_file[future]

            try:
                success, msg = future.result()
                if success:
                    success_count += 1
                    print(f"[{completed}/{total_files}] ✓ {filename}")
                else:
                    print(f"[{completed}/{total_files}] ✗ {filename} - {msg}")
            except Exception as e:
                print(f"[{completed}/{total_files}] ☠ {filename} - Critical Error: {e}")

    print("Processing Complete.")
    print(f"Success: {success_count}")
    print(f"Failed: {total_files - success_count}")
    print(f"XML files saved to: {args.output}")


if __name__ == "__main__":
    main()
