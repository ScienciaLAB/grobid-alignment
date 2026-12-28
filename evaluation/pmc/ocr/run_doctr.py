"""Run docTR on scanned PDFs and write a searchable PDF for each.

docTR runs on CPU, like Tesseract and Indra.

docTR settings: default detection and recognition models, plus its layout model
and reading order.

docTR's line boxes are taller than Tesseract's, so their height is scaled by
--height-scale 0.705 before the text size is rounded.


Usage:
  run_doctr.py <scanned_pdf_dir> <out_dir> [--words-dir DIR] [--workers 4]
"""

import os

# One CPU thread per document, set before numpy, OpenCV or PyTorch load.
for _var in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "MKL_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "NUMEXPR_NUM_THREADS",
):
    os.environ[_var] = "1"

import argparse  # noqa: E402
import io  # noqa: E402
import json  # noqa: E402
import multiprocessing  # noqa: E402
import time  # noqa: E402
from concurrent.futures import ProcessPoolExecutor, as_completed  # noqa: E402
from importlib.metadata import version  # noqa: E402
from pathlib import Path  # noqa: E402

import fitz  # noqa: E402
import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from text_layer import add_text_layer  # noqa: E402

_predictor = None


def load_predictor():
    """Load the models once per process (downloaded on the first run)."""
    global _predictor
    import torch
    from doctr.models import ocr_predictor

    torch.set_num_threads(1)
    _predictor = ocr_predictor(
        pretrained=True, detect_layout=True, keep_reading_order=True
    ).to("cpu")


def to_pixels(geometry, width, height):
    (x0, y0), (x1, y1) = geometry
    return [
        float(x0) * width,
        float(y0) * height,
        float(x1) * width,
        float(y1) * height,
    ]


def read_pages(pdf):
    """docTR's lines and words for each page image of a scanned PDF."""
    pages = []
    with fitz.open(pdf) as doc:
        for number, page in enumerate(doc):
            images = page.get_images()
            if len(images) != 1:
                raise ValueError(
                    f"page {number + 1} has {len(images)} images, expected 1"
                )
            data = doc.extract_image(images[0][0])["image"]
            rgb = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
            height, width = rgb.shape[:2]
            result = _predictor([rgb]).pages[0]
            pages.append(
                [
                    {
                        "box": to_pixels(line.geometry, width, height),
                        "text": " ".join(w.value for w in line.words),
                        "words": [
                            {
                                "box": to_pixels(w.geometry, width, height),
                                "text": w.value,
                                "conf": float(w.confidence),
                            }
                            for w in line.words
                        ],
                    }
                    for block in result.blocks
                    for line in block.lines
                ]
            )
    return pages


def run_doctr(pdf, out, words_json, height_scale):
    start = time.perf_counter()
    pages = read_pages(pdf)
    ocr_seconds = time.perf_counter() - start
    tmp = words_json.with_suffix(".tmp")
    tmp.write_text(json.dumps(pages))
    os.replace(tmp, words_json)
    tmp = out.with_suffix(".tmp")
    add_text_layer(pdf, pages, tmp, height_scale)
    os.replace(tmp, out)
    return len(pages), ocr_seconds, time.perf_counter() - start


def main():
    ap = argparse.ArgumentParser(description="Run docTR on scanned PDFs.")
    ap.add_argument("pdf_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    ap.add_argument(
        "--words-dir",
        type=Path,
        default=None,
        help="where docTR's lines and words go (default: <out_dir>_words)",
    )
    ap.add_argument(
        "--workers", type=int, default=4, help="each one loads its own models"
    )
    ap.add_argument("--height-scale", type=float, default=0.705)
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
    if not todo:
        return 0
    load_predictor()  # download the models once, before the workers start

    log = a.out_dir / "_run_log.jsonl"
    failures = 0
    pool = ProcessPoolExecutor(
        a.workers,
        mp_context=multiprocessing.get_context("spawn"),  # PyTorch is not fork-safe
        initializer=load_predictor,
    )
    with pool, log.open("a") as log_file:
        futures = {
            pool.submit(
                run_doctr,
                p,
                a.out_dir / p.name,
                words_dir / f"{p.stem}.json",
                a.height_scale,
            ): p
            for p in todo
        }
        for n, future in enumerate(as_completed(futures), 1):
            p = futures[future]
            # same fields as run_indra.py's log
            entry = {
                "document": p.name,
                "success": True,
                "doctr": version("python-doctr"),
            }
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
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
