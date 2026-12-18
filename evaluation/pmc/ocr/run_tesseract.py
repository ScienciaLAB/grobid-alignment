"""Run Tesseract on scanned PDFs and keep the searchable PDF it produces.

Tesseract reads images, not PDFs, so the page images are first taken out of the
scanned PDF (see pdf_to_scanned_pdf.py) unchanged. Tesseract runs with its default
settings and its PDF is kept exactly as it is written. Resumable: existing outputs
are skipped. The time per document is written to <out_dir>/_run_log.jsonl.

Usage:
  run_tesseract.py <scanned_pdf_dir> <out_dir> [--dpi 300] [--lang eng] [--workers 4]
"""

import argparse
import json
import os
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import fitz


def extract_page_images(pdf, folder):
    paths = []
    with fitz.open(pdf) as doc:
        for number, page in enumerate(doc):
            images = page.get_images()
            if len(images) != 1:
                raise ValueError(
                    f"page {number + 1} has {len(images)} images, expected 1"
                )
            image = doc.extract_image(images[0][0])
            path = Path(folder) / f"{number:04d}.{image['ext']}"
            path.write_bytes(image["image"])
            paths.append(path)
    return paths


def run_tesseract(pdf, out, dpi, lang):
    start = time.perf_counter()
    with tempfile.TemporaryDirectory() as folder:
        images = extract_page_images(pdf, folder)
        image_list = Path(folder) / "pages.txt"
        image_list.write_text("\n".join(map(str, images)) + "\n")
        result = subprocess.run(
            ["tesseract", image_list, Path(folder) / "ocr"]
            + ["--dpi", str(dpi), "-l", lang, "pdf"],
            capture_output=True,
            text=True,
            # one thread per document: the parallelism comes from --workers
            env={**os.environ, "OMP_THREAD_LIMIT": "1"},
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip()[-500:])
        ocr_pdf = Path(folder) / "ocr.pdf"
        with fitz.open(ocr_pdf) as check:
            if len(check) != len(images):
                raise ValueError(f"{len(check)} pages instead of {len(images)}")
        tmp = out.with_suffix(".tmp")
        tmp.write_bytes(ocr_pdf.read_bytes())
        os.replace(tmp, out)
    return len(images), time.perf_counter() - start


def main():
    ap = argparse.ArgumentParser(description="Run Tesseract on scanned PDFs.")
    ap.add_argument("pdf_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--dpi", type=int, default=300, help="dpi of the page images")
    ap.add_argument("--lang", default="eng")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, help="only the first N PDFs")
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(a.pdf_dir.glob("*.pdf"))[: a.limit]
    todo = [p for p in pdfs if not (a.out_dir / p.name).exists()]
    print(f"{len(todo)} of {len(pdfs)} PDFs to OCR -> {a.out_dir}", flush=True)

    failed = 0
    with (
        open(a.out_dir / "_run_log.jsonl", "a") as log,
        ThreadPoolExecutor(max_workers=a.workers) as pool,
    ):
        jobs = {
            pool.submit(run_tesseract, p, a.out_dir / p.name, a.dpi, a.lang): p
            for p in todo
        }
        for i, job in enumerate(as_completed(jobs), 1):
            entry = {"document": jobs[job].name, "success": True}
            try:
                entry["pages"], seconds = job.result()
                entry["seconds"] = round(seconds, 2)
            except Exception as e:
                failed += 1
                entry.update(success=False, error=str(e))
                print(f"FAILED {jobs[job].name}: {e}", flush=True)
            log.write(json.dumps(entry) + "\n")
            log.flush()
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    print(f"DONE ok={len(todo) - failed} failed={failed}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
