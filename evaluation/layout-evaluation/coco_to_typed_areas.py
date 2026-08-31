"""
Turn COCO layout ground truth into GROBID typed areas — the oracle masks.

The masking pipeline feeds GROBID a per-document JSON of
`{page, x, y, width, height, type}` in PDF points (see
`local/paddle_inference.py:load_transform_elements`). This script produces the
same file from a human-annotated COCO set, so the identical GROBID run can be
scored with a perfect detector in place of PP-DocLayout.

COCO boxes live in page-image pixels; the scale factor to PDF points is read
per page from the PDF itself, so it also handles datasets whose renders are not
at 72 dpi.

Usage:
  python evaluation/layout-evaluation/coco_to_typed_areas.py \
    --coco /data/.../publaynet/val.json \
    --pdf-dir data/publaynet/pdf \
    --output data/publaynet/oracle-masks \
    --dataset publaynet
"""

import argparse
import json
import os
import re
from collections import defaultdict

import fitz

# COCO category name -> GROBID typed-area type. Names not listed are not masked.
TYPE_MAPS = {
    "publaynet": {
        "table": "table",
        "figure": "figure",
    },
    "doclaynet": {
        "Table": "table",
        "Picture": "figure",
        "Formula": "equation",
        "Page-header": "paratext",
        "Page-footer": "paratext",
    },
}

PUBLAYNET_NAME = re.compile(r"^(?P<doc>.+)_(?P<page>\d+)\.[a-zA-Z]+$")


def document_and_page(image, dataset, page_offset):
    """(document id, 1-based page number) for a COCO image entry."""
    if dataset == "publaynet":
        match = PUBLAYNET_NAME.match(image["file_name"])
        if not match:
            return None, None
        return match.group("doc"), int(match.group("page")) + page_offset
    doc = os.path.splitext(image["doc_name"])[0]
    return doc, image["page_no"] + page_offset


def main():
    parser = argparse.ArgumentParser(
        description="COCO ground truth -> GROBID typed areas"
    )
    parser.add_argument("--coco", required=True, help="COCO annotations JSON")
    parser.add_argument("--pdf-dir", required=True, help="Folder with <document>.pdf")
    parser.add_argument("--output", required=True, help="Folder for <document>.json")
    parser.add_argument("--dataset", choices=sorted(TYPE_MAPS), default="publaynet")
    parser.add_argument(
        "--page-offset",
        type=int,
        default=1,
        help="Added to the dataset page index to reach GROBID's 1-based pages",
    )
    parser.add_argument(
        "--margin",
        type=float,
        default=0.0,
        help="Points of padding added around every mask",
    )
    parser.add_argument(
        "--require-complete",
        action="store_true",
        help="Skip documents whose annotated pages do not cover the whole PDF; "
        "without it, unannotated pages simply receive no masks",
    )
    args = parser.parse_args()

    with open(args.coco, "r", encoding="utf-8") as f:
        coco = json.load(f)

    type_map = TYPE_MAPS[args.dataset]
    keep = {
        c["id"]: type_map[c["name"]]
        for c in coco["categories"]
        if c["name"] in type_map
    }

    anns_by_image = defaultdict(list)
    for ann in coco["annotations"]:
        if ann["category_id"] in keep:
            anns_by_image[ann["image_id"]].append(ann)

    images_by_doc = defaultdict(list)
    for image in coco["images"]:
        doc, page = document_and_page(image, args.dataset, args.page_offset)
        if doc is not None:
            images_by_doc[doc].append((page, image))

    os.makedirs(args.output, exist_ok=True)
    written = skipped_no_pdf = skipped_incomplete = 0

    for doc, pages in sorted(images_by_doc.items()):
        pdf_path = os.path.join(args.pdf_dir, f"{doc}.pdf")
        if not os.path.exists(pdf_path):
            skipped_no_pdf += 1
            continue

        with fitz.open(pdf_path) as pdf:
            if args.require_complete and len(pages) != pdf.page_count:
                skipped_incomplete += 1
                continue

            areas = []
            for page_no, image in sorted(pages):
                if not 1 <= page_no <= pdf.page_count:
                    continue
                rect = pdf[page_no - 1].rect
                sx = rect.width / image["width"]
                sy = rect.height / image["height"]
                for ann in anns_by_image[image["id"]]:
                    x, y, w, h = ann["bbox"]
                    areas.append(
                        {
                            "page": page_no,
                            "x": int(x * sx - args.margin),
                            "y": int(y * sy - args.margin),
                            "width": int(w * sx + 2 * args.margin),
                            "height": int(h * sy + 2 * args.margin),
                            "type": keep[ann["category_id"]],
                        }
                    )

        with open(os.path.join(args.output, f"{doc}.json"), "w", encoding="utf-8") as f:
            json.dump(areas, f, indent=2)
        written += 1

    print(f"typed-area files written: {written}")
    print(f"skipped, no PDF: {skipped_no_pdf}")
    if args.require_complete:
        print(f"skipped, incomplete page coverage: {skipped_incomplete}")


if __name__ == "__main__":
    main()
