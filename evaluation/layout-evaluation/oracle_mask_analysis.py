"""
Oracle-mask analysis on DocLayNet.

The masking pipeline does not need boxes that are *correct* in the COCO sense,
it needs boxes that cover the page area GROBID should never see (tables,
figures, equations, headers/footers) without covering body text. mAP does not
measure that: a detector can lose AP for sloppy localisation while still
suppressing the whole table, and it can keep a high AP while eating a column of
text.

This script scores the detector against the mask an *oracle* detector would
produce, i.e. the DocLayNet ground-truth boxes converted with the same label
aggregation the pipeline uses (see `local/paddle_inference_batch.py`):

    coverage       area(GT_mask & PRED_mask) / area(GT_mask)
                   share of the "must be hidden" area the detector hides
    precision      area(GT_mask & PRED_mask) / area(PRED_mask)
    body damage    area(BODY & PRED_mask) / area(BODY)
                   share of body text the detector hides by mistake; the
                   oracle is 0 by construction

plus per-category coverage and, per GT box, the fraction of boxes that are
suppressed (>= --full-coverage of their area masked) or missed (<= --miss-
coverage). Areas are accumulated on the 1025x1025 DocLayNet page raster, so
overlapping boxes are counted once.

Usage:
  python evaluation/layout-evaluation/oracle_mask_analysis.py \
    --gt /data/workspace/lfoppiano/data/doclaynet/COCO/val.json \
    --pred /data/workspace/lfoppiano/data/preds/PP-DocLayout-L-72dpi \
    --output docs/layout-detection/oracle_mask_PP-DocLayout-L.json
"""

import argparse
import json
import os
from collections import defaultdict

import numpy as np

# DocLayNet ids: 1 Caption, 2 Footnote, 3 Formula, 4 List-item, 5 Page-footer,
# 6 Page-header, 7 Picture, 8 Section-header, 9 Table, 10 Text, 11 Title
DOCLAYNET_NAMES = {
    1: "Caption",
    2: "Footnote",
    3: "Formula",
    4: "List-item",
    5: "Page-footer",
    6: "Page-header",
    7: "Picture",
    8: "Section-header",
    9: "Table",
    10: "Text",
    11: "Title",
}

# What an oracle would mask, in the pipeline's own typed-area vocabulary.
GT_MASK_SET = {
    7: "figure",
    9: "table",
    3: "equation",
    6: "paratext",
    5: "paratext",
}

# Caption-merged ("grouped") masks additionally swallow the caption.
GT_MASK_SET_GROUPED = {**GT_MASK_SET, 1: "figure"}

# Body text: what masking must leave intact.
GT_BODY_IDS = (10, 4, 8, 11)

# Exactly the labels `paddle_inference_batch.py --only grobid` turns into typed
# areas. Anything Paddle emits outside this set is not masked by the pipeline.
PRED_MASK_SET = {
    "figure": "figure",
    "image": "figure",
    "chart": "figure",
    "figure_text": "figure",
    "chart_text": "figure",
    "table": "table",
    "table_text": "table",
    "equation": "equation",
    "formula": "equation",
    "equation_text": "equation",
    "header": "paratext",
    "footer": "paratext",
}

# Labels the aggregation drops today although they denote maskable material.
# Reported as a separate variant: the headroom from the label map alone.
# `display_formula` matters most: PP-DocLayoutV3 renamed the formula classes, so
# the deployed aggregation masks no equation at all when run with V3.
# `inline_formula` is deliberately absent — it sits inside a text line, masking
# it would delete body text.
PRED_MASK_SET_EXTENDED = {
    **PRED_MASK_SET,
    "seal": "figure",
    "header_image": "figure",
    "footer_image": "figure",
    "display_formula": "equation",
    "formula_number": "equation",
    "number": "paratext",
}

PRED_MASK_SET_GROUPED = {
    **PRED_MASK_SET,
    "figure_title": "figure",
    "table_title": "figure",
    "chart_title": "figure",
}


def fill(mask, box):
    """Paint an axis-aligned [x, y, w, h] box onto a boolean page raster."""
    h, w = mask.shape
    x1 = max(0, round(box[0]))
    y1 = max(0, round(box[1]))
    x2 = min(w, round(box[0] + box[2]))
    y2 = min(h, round(box[1] + box[3]))
    if x2 > x1 and y2 > y1:
        mask[y1:y2, x1:x2] = True


def box_coverage(mask, box):
    """Fraction of a GT box's area already covered by `mask`."""
    h, w = mask.shape
    x1 = max(0, round(box[0]))
    y1 = max(0, round(box[1]))
    x2 = min(w, round(box[0] + box[2]))
    y2 = min(h, round(box[1] + box[3]))
    if x2 <= x1 or y2 <= y1:
        return None
    window = mask[y1:y2, x1:x2]
    return float(window.sum()) / window.size


class Accumulator:
    """Area and box counters for one mask variant, one group of pages."""

    def __init__(self):
        self.pages = 0
        self.gt_area = 0
        self.pred_area = 0
        self.inter_area = 0
        self.body_area = 0
        self.body_masked = 0
        self.cat_area = defaultdict(int)
        self.cat_covered = defaultdict(int)
        self.boxes = defaultdict(int)
        self.boxes_suppressed = defaultdict(int)
        self.boxes_missed = defaultdict(int)
        self.box_coverage_sum = defaultdict(float)

    def as_dict(self):
        def ratio(num, den):
            return round(num / den, 4) if den else None

        per_category = {}
        for cid, area in sorted(self.cat_area.items()):
            name = DOCLAYNET_NAMES[cid]
            n = self.boxes[cid]
            per_category[name] = {
                "gt_boxes": n,
                "area_coverage": ratio(self.cat_covered[cid], area),
                "mean_box_coverage": ratio(self.box_coverage_sum[cid], n),
                "suppressed_rate": ratio(self.boxes_suppressed[cid], n),
                "missed_rate": ratio(self.boxes_missed[cid], n),
            }
        return {
            "pages": self.pages,
            "coverage": ratio(self.inter_area, self.gt_area),
            "precision": ratio(self.inter_area, self.pred_area),
            "body_damage": ratio(self.body_masked, self.body_area),
            "gt_mask_page_share": ratio(self.gt_area, self.pages * 1025 * 1025),
            "pred_mask_page_share": ratio(self.pred_area, self.pages * 1025 * 1025),
            "per_category": per_category,
        }


def analyse(gt_path, pred_dir, variants, score_threshold, full_cov, miss_cov):
    with open(gt_path, "r", encoding="utf-8") as f:
        coco = json.load(f)

    anns_by_image = defaultdict(list)
    for ann in coco["annotations"]:
        anns_by_image[ann["image_id"]].append(ann)

    # variant -> group -> Accumulator ("all" plus one group per doc_category)
    acc = {v: defaultdict(Accumulator) for v in variants}
    missing = 0

    for image in coco["images"]:
        stem = os.path.splitext(image["file_name"])[0]
        pred_path = os.path.join(pred_dir, f"{stem}.json")
        if not os.path.exists(pred_path):
            missing += 1
            continue
        with open(pred_path, "r", encoding="utf-8") as f:
            pred_boxes = json.load(f)["boxes"]
        pred_boxes = [b for b in pred_boxes if b.get("score", 1.0) >= score_threshold]

        h, w = image["height"], image["width"]
        anns = anns_by_image[image["id"]]
        groups = ("all", image["doc_category"])

        body = np.zeros((h, w), dtype=bool)
        for ann in anns:
            if ann["category_id"] in GT_BODY_IDS:
                fill(body, ann["bbox"])

        for variant, (gt_set, pred_set) in variants.items():
            gt_mask = np.zeros((h, w), dtype=bool)
            for ann in anns:
                if ann["category_id"] in gt_set:
                    fill(gt_mask, ann["bbox"])

            pred_mask = np.zeros((h, w), dtype=bool)
            for box in pred_boxes:
                if box["label"] in pred_set:
                    x1, y1, x2, y2 = box["coordinate"]
                    fill(pred_mask, [x1, y1, x2 - x1, y2 - y1])

            # Body area already inside the oracle mask (a caption sitting on a
            # figure, say) is not damage: the oracle hides it too.
            body_only = body & ~gt_mask
            inter = gt_mask & pred_mask

            for group in groups:
                a = acc[variant][group]
                a.pages += 1
                a.gt_area += int(gt_mask.sum())
                a.pred_area += int(pred_mask.sum())
                a.inter_area += int(inter.sum())
                a.body_area += int(body_only.sum())
                a.body_masked += int((body_only & pred_mask).sum())

            for ann in anns:
                cid = ann["category_id"]
                if cid not in gt_set:
                    continue
                cov = box_coverage(pred_mask, ann["bbox"])
                if cov is None:
                    continue
                for group in groups:
                    a = acc[variant][group]
                    a.boxes[cid] += 1
                    a.box_coverage_sum[cid] += cov
                    a.cat_area[cid] += int(ann["bbox"][2] * ann["bbox"][3])
                    a.cat_covered[cid] += int(cov * ann["bbox"][2] * ann["bbox"][3])
                    a.boxes_suppressed[cid] += cov >= full_cov
                    a.boxes_missed[cid] += cov <= miss_cov

    return acc, missing


def main():
    parser = argparse.ArgumentParser(
        description="Oracle-mask analysis of a layout detector on DocLayNet"
    )
    parser.add_argument("--gt", required=True, help="DocLayNet COCO JSON (validation)")
    parser.add_argument(
        "--pred", required=True, help="Folder of per-page prediction JSONs"
    )
    parser.add_argument(
        "--output", required=True, help="Where to write the result JSON"
    )
    parser.add_argument("--score-threshold", type=float, default=0.5)
    parser.add_argument(
        "--full-coverage",
        type=float,
        default=0.9,
        help="Box counts as suppressed above this covered fraction",
    )
    parser.add_argument(
        "--miss-coverage",
        type=float,
        default=0.1,
        help="Box counts as missed at or below this covered fraction",
    )
    args = parser.parse_args()

    variants = {
        "pipeline": (GT_MASK_SET, PRED_MASK_SET),
        "extended_labels": (GT_MASK_SET, PRED_MASK_SET_EXTENDED),
        "grouped": (GT_MASK_SET_GROUPED, PRED_MASK_SET_GROUPED),
    }

    acc, missing = analyse(
        args.gt,
        args.pred,
        variants,
        args.score_threshold,
        args.full_coverage,
        args.miss_coverage,
    )

    result = {
        "gt": args.gt,
        "pred": args.pred,
        "score_threshold": args.score_threshold,
        "full_coverage": args.full_coverage,
        "miss_coverage": args.miss_coverage,
        "pages_without_prediction": missing,
        "variants": {
            variant: {group: a.as_dict() for group, a in sorted(groups.items())}
            for variant, groups in acc.items()
        },
    }

    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(result, f, indent=2)

    for variant, groups in result["variants"].items():
        overall = groups["all"]
        print(
            f"{variant:16s} coverage {overall['coverage']}  "
            f"precision {overall['precision']}  "
            f"body damage {overall['body_damage']}  "
            f"(pages {overall['pages']})"
        )
    print(f"written to {args.output}")


if __name__ == "__main__":
    main()
