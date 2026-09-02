"""Batch process PDFs with GROBID processFulltextDocument WITHOUT typed areas.

Same request shape as run_grobid_typed_areas.py (same teiCoordinates), minus the
typedAreas payload, so the comparison isolates the visual-region contribution.
"""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests


def process_document(pdf_path, output_dir, api_url):
    pdf_name = os.path.basename(pdf_path)
    file_stem = Path(pdf_path).stem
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

    try:
        with open(pdf_path, "rb") as f:
            files = {"input": (pdf_name, f, "application/pdf")}
            response = requests.post(
                endpoint,
                files=files,
                data=data,
                headers={"Accept": "application/xml"},
                timeout=300,
            )
        if response.status_code == 200:
            with open(
                os.path.join(output_dir, f"{file_stem}.tei.xml"), "w", encoding="utf-8"
            ) as f:
                f.write(response.text)
            return True, None
        elif response.status_code == 204:
            return False, "Grobid returned 204 (No content extracted)"
        return False, f"HTTP Error {response.status_code}"
    except requests.RequestException as e:
        return False, f"Connection failed: {e!s}"


def main():
    parser = argparse.ArgumentParser(
        description="Batch process PDFs without typed areas"
    )
    parser.add_argument("pdf_dir")
    parser.add_argument("--url", required=True)
    parser.add_argument("--output", "-o", required=True)
    parser.add_argument("--workers", "-w", type=int, default=4)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)
    pdf_files = sorted(Path(args.pdf_dir).glob("*.pdf"))
    if not args.force:
        pdf_files = [
            p for p in pdf_files if not Path(args.output, f"{p.stem}.tei.xml").exists()
        ]
    total = len(pdf_files)
    print(f"{total} PDFs to process")

    ok = 0
    with ThreadPoolExecutor(max_workers=args.workers) as ex:
        futs = {
            ex.submit(process_document, str(p), args.output, args.url): p.name
            for p in pdf_files
        }
        for i, fut in enumerate(as_completed(futs), 1):
            success, msg = fut.result()
            ok += success
            mark = "✓" if success else f"✗ {msg}"
            print(f"[{i}/{total}] {mark} {futs[fut]}")

    print(f"Success: {ok}")
    print(f"Failed: {total - ok}")


if __name__ == "__main__":
    main()
