"""
Check that PubLayNet boxes still line up with the PMC PDFs we can download today.

PubLayNet was annotated in 2019 against the PMC OA packages of the time, and
the PDFs now served by the PMC Cloud bucket are re-fetched copies. Before using
the annotations as oracle masks we verify, per document:

  pdf_pages          pages in the PDF
  annotated_pages    pages PubLayNet annotated (it drops pages it could not
                     align, usually the tail)
  fraction           annotated_pages / pdf_pages — the share of the document the
                     oracle can see. Masking is only applied to annotated pages,
                     for the oracle *and* for the detector, so both conditions
                     stay comparable, but a document that is mostly unannotated
                     tests very little
  word_alignment     share of PDF words whose centre falls inside some GT box.
                     Near 1 means the annotation and the PDF describe the same
                     rendering; a low value means the PDF changed since 2019 and
                     the boxes point at the wrong place

Usage:
  python evaluation/layout-evaluation/publaynet_validate_alignment.py \
    --coco /data/workspace/lfoppiano/data/publaynet/train_complete_subset.json \
    --pdf-dir /data/workspace/lfoppiano/data/publaynet/sources/pdf \
    --output /data/workspace/lfoppiano/data/publaynet/alignment.json
"""

import argparse
import json
import os
import re
from collections import defaultdict

import fitz

PUBLAYNET_NAME = re.compile(r"^(?P<doc>PMC\d+)_(?P<page>\d+)\.[a-zA-Z]+$")


def load_annotations(coco_path):
    with open(coco_path, "r", encoding="utf-8") as f:
        coco = json.load(f)
    boxes_by_image = defaultdict(list)
    for ann in coco["annotations"]:
        boxes_by_image[ann["image_id"]].append(ann["bbox"])
    images_by_doc = defaultdict(dict)
    for image in coco["images"]:
        match = PUBLAYNET_NAME.match(image["file_name"])
        if match:
            images_by_doc[match.group("doc")][int(match.group("page"))] = image
    return images_by_doc, boxes_by_image


def word_alignment(pdf, pages, boxes_by_image):
    """Share of PDF words that land inside an annotated region."""
    total = inside = 0
    for page_index, image in sorted(pages.items()):
        if page_index >= pdf.page_count:
            continue
        page = pdf[page_index]
        sx = page.rect.width / image["width"]
        sy = page.rect.height / image["height"]
        boxes = [
            (x * sx, y * sy, (x + w) * sx, (y + h) * sy)
            for x, y, w, h in boxes_by_image[image["id"]]
        ]
        for word in page.get_text("words"):
            cx = (word[0] + word[2]) / 2
            cy = (word[1] + word[3]) / 2
            total += 1
            if any(x1 <= cx <= x2 and y1 <= cy <= y2 for x1, y1, x2, y2 in boxes):
                inside += 1
    return inside / total if total else 0.0, total


def main():
    parser = argparse.ArgumentParser(
        description="Validate PubLayNet boxes against PMC PDFs"
    )
    parser.add_argument("--coco", required=True)
    parser.add_argument("--pdf-dir", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--min-fraction", type=float, default=0.8)
    parser.add_argument("--min-alignment", type=float, default=0.9)
    parser.add_argument("--min-words", type=int, default=500)
    args = parser.parse_args()

    images_by_doc, boxes_by_image = load_annotations(args.coco)

    report = {}
    for name in sorted(os.listdir(args.pdf_dir)):
        if not name.endswith(".pdf"):
            continue
        doc = name[:-4]
        pages = images_by_doc.get(doc)
        if not pages:
            report[doc] = {"kept": False, "reason": "no annotations"}
            continue
        try:
            with fitz.open(os.path.join(args.pdf_dir, name)) as pdf:
                alignment, words = word_alignment(pdf, pages, boxes_by_image)
                page_count = pdf.page_count
        except Exception as exc:  # noqa: BLE001 - a broken PDF is a data problem
            report[doc] = {"kept": False, "reason": f"unreadable PDF: {exc}"}
            continue

        fraction = len(pages) / page_count if page_count else 0.0
        reasons = []
        if fraction < args.min_fraction:
            reasons.append(f"only {fraction:.0%} of pages annotated")
        if alignment < args.min_alignment:
            reasons.append(f"word alignment {alignment:.2f}")
        if words < args.min_words:
            reasons.append(f"only {words} words")
        report[doc] = {
            "kept": not reasons,
            "pdf_pages": page_count,
            "annotated_pages": len(pages),
            "fraction": round(fraction, 3),
            "word_alignment": round(alignment, 3),
            "words": words,
            "reason": "; ".join(reasons) or None,
        }

    kept = sorted(d for d, r in report.items() if r["kept"])
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump({"kept": kept, "documents": report}, f, indent=2)

    checked = len(report)
    print(f"checked {checked} documents, kept {len(kept)}")
    dropped = [(d, r.get("reason")) for d, r in report.items() if not r["kept"]]
    causes = defaultdict(int)
    for _, reason in dropped:
        causes[(reason or "").split(";")[0].split(" ")[0]] += 1
    for cause, n in sorted(causes.items(), key=lambda kv: -kv[1]):
        print(f"  dropped, {cause}: {n}")
    print(f"written to {args.output}")


if __name__ == "__main__":
    main()
