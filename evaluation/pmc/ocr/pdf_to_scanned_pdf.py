"""Turn born-digital PDFs into scanned PDFs: one image per page, no text layer.

Each page is rendered in color and stored losslessly on a page of the same size.
Nothing else is changed (no noise, no blur, no grayscale). Resumable: existing
outputs are skipped.

Usage:
  pdf_to_scanned_pdf.py <pdf_dir> <out_dir> [--dpi 300] [--workers 4] [--limit 10]
"""

import argparse
import os
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import fitz


def to_scanned_pdf(pdf, out, dpi):
    tmp = out.with_suffix(".tmp")
    with fitz.open(pdf) as source, fitz.open() as scanned:
        for page in source:
            image = page.get_pixmap(dpi=dpi, colorspace=fitz.csRGB, alpha=False)
            new_page = scanned.new_page(width=page.rect.width, height=page.rect.height)
            new_page.insert_image(new_page.rect, stream=image.tobytes("png"))
        scanned.save(tmp, deflate=True)
        pages = len(source)

    with fitz.open(tmp, filetype="pdf") as check:
        if len(check) != pages:
            raise ValueError(f"{len(check)} pages instead of {pages}")
        if any(page.get_text().strip() for page in check):
            raise ValueError("the scanned PDF still contains text")
    os.replace(tmp, out)
    return pages


def main():
    ap = argparse.ArgumentParser(description="Turn PDFs into scanned PDFs.")
    ap.add_argument("pdf_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument("--dpi", type=int, default=300)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, help="only the first N PDFs")
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)

    pdfs = sorted(a.pdf_dir.glob("*.pdf"))[: a.limit]
    todo = [p for p in pdfs if not (a.out_dir / p.name).exists()]
    print(f"{len(todo)} of {len(pdfs)} PDFs to scan -> {a.out_dir}", flush=True)

    failed = pages = 0
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        jobs = {
            pool.submit(to_scanned_pdf, p, a.out_dir / p.name, a.dpi): p for p in todo
        }
        for i, job in enumerate(as_completed(jobs), 1):
            try:
                pages += job.result()
            except Exception as e:
                failed += 1
                print(f"FAILED {jobs[job].name}: {e}", flush=True)
            if i % 100 == 0:
                print(f"{i}/{len(todo)}", flush=True)
    print(f"DONE ok={len(todo) - failed} failed={failed} pages={pages}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
