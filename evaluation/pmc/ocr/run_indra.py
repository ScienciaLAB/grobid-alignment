"""Run Indra OCR on scanned PDFs and write a searchable PDF for each.

Indra settings: default model, maths off (it would write LaTeX into the text),
word boxes on, OCR mode (read the image, ignore any text layer)

Indra's line boxes are 1.4% shorter than Tesseract's (median of 893 lines), so
their height is scaled by --height-scale 1.014 before the text size is rounded:
otherwise 9 pt text comes out as 8 pt.

Resumable: existing outputs are skipped. The time per document is written to
<out_dir>/_run_log.jsonl.

Usage:
  run_indra.py <scanned_pdf_dir> <out_dir> [--words-dir DIR] [--workers 4] [--rtl]
"""

import os

# One thread per document, set before numpy, OpenCV or ONNX Runtime load.
for _var in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
    "OMP_THREAD_LIMIT",
):
    os.environ[_var] = "1"

import argparse  # noqa: E402
import json  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from importlib.metadata import version  # noqa: E402
from pathlib import Path  # noqa: E402

import fitz  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from text_layer import add_text_layer  # noqa: E402

_converter = None


def converter():
    global _converter
    if _converter is None:
        import cv2
        import indra_ocr

        cv2.setNumThreads(1)
        _converter = indra_ocr.load(threads=1, math=False, words=True, mode="ocr")
    return _converter


def read_pages(pdf):
    """Indra's lines and words for each page image of a scanned PDF."""
    pages = []
    with fitz.open(pdf) as doc:
        for number, page in enumerate(doc):
            images = page.get_images()
            if len(images) != 1:
                raise ValueError(
                    f"page {number + 1} has {len(images)} images, expected 1"
                )
            image = doc.extract_image(images[0][0])
            with tempfile.NamedTemporaryFile(suffix="." + image["ext"]) as tmp:
                tmp.write(image["image"])
                tmp.flush()
                gray = np.asarray(Image.open(tmp.name).convert("L"))
            result = converter().ocr(gray)
            pages.append(
                [
                    {
                        "box": [float(v) for v in line.box],
                        "text": line.text,
                        "conf": line.conf,
                        "words": [
                            {"box": [float(v) for v in w.box], "text": w.text}
                            for w in (line.words or [])
                        ],
                    }
                    for line in result.lines
                ]
            )
    return pages


def run_indra(pdf, out, words_json, height_scale, rtl=False):
    start = time.perf_counter()
    pages = read_pages(pdf)
    ocr_seconds = time.perf_counter() - start
    tmp = words_json.with_suffix(".tmp")
    tmp.write_text(json.dumps(pages))
    os.replace(tmp, words_json)
    tmp = out.with_suffix(".tmp")
    add_text_layer(pdf, pages, tmp, height_scale, rtl)
    os.replace(tmp, out)
    return len(pages), ocr_seconds, time.perf_counter() - start


def main():
    ap = argparse.ArgumentParser(description="Run Indra OCR on scanned PDFs.")
    ap.add_argument("pdf_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument(
        "--words-dir",
        type=Path,
        default=None,
        help="where Indra's lines and words go (default: <out_dir>_words)",
    )
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--height-scale", type=float, default=1.014)
    ap.add_argument("--rtl", action="store_true", help="for Arabic: see text_layer.py")
    ap.add_argument("--limit", type=int, default=None)
    a = ap.parse_args()

    words_dir = a.words_dir or a.out_dir.with_name(a.out_dir.name + "_words")
    a.out_dir.mkdir(parents=True, exist_ok=True)
    words_dir.mkdir(parents=True, exist_ok=True)
    todo = [
        p for p in sorted(a.pdf_dir.glob("*.pdf")) if not (a.out_dir / p.name).exists()
    ]
    if a.limit:
        todo = todo[: a.limit]
    print(f"{len(todo)} documents to process", flush=True)

    log = a.out_dir / "_run_log.jsonl"
    failures = 0
    with ProcessPoolExecutor(a.workers) as pool, log.open("a") as log_file:
        futures = {
            pool.submit(
                run_indra,
                p,
                a.out_dir / p.name,
                words_dir / f"{p.stem}.json",
                a.height_scale,
                a.rtl,
            ): p
            for p in todo
        }
        for n, future in enumerate(as_completed(futures), 1):
            p = futures[future]
            # same fields as run_tesseract.py's log, plus the OCR time alone
            entry = {"document": p.name, "success": True, "indra": version("indra-ocr")}
            try:
                pages, ocr_s, total_s = future.result()
                entry.update(
                    pages=pages, seconds=round(total_s, 2), ocr_seconds=round(ocr_s, 2)
                )
            except Exception as e:  # noqa: BLE001 - keep going, log the failure
                failures += 1
                entry.update(success=False, error=str(e)[-500:])
                print(f"FAILED {p.name}: {e}", flush=True)
            log_file.write(json.dumps(entry) + "\n")
            log_file.flush()
            if n % 50 == 0 or n == len(todo):
                print(f"{n}/{len(todo)} done, {failures} failures", flush=True)


if __name__ == "__main__":
    main()
