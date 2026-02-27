import json
import os
import glob
import argparse
from pathlib import Path
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval
import sys
import io


def get_ladas_to_doclaynet_map():
    """
    DocLayNet Class IDs:
    1: Caption, 2: Footnote, 3: Formula, 4: List-item,
    5: Page-footer, 6: Page-header, 7: Picture,
    8: Section-header, 9: Table, 10: Text, 11: Title
    """
    return {
        # TABLE
        "TableZone": 9,
        # Picture
        "FigureZone": 7,
        "GraphicZone": 7,
        "GraphicZone-Part": 7,
        "GraphicZone-TextualContent": 7,  # Text inside image is part of image
        "GraphicZone-Decoration": 7,
        # FORMULA
        "GraphicZone-Maths": 3,
        # --- PARATEXT Dynamic Mapping
        "RunningTitleZone": "DYNAMIC",  # Header or Footer (Check Y coord)
        "NumberingZone": "DYNAMIC",  # Page Number -> Header or Footer (Check Y coord)
        # CAPTIONS
        "FigureZone-FigDesc": 1,
        "FigureZone-Head": 1,
        "GraphicZone-FigDesc": 1,
        "GraphicZone-Head": 1,
        "TableZone-Head": 1,
        "MainZone-Head": "DYNAMIC_TITLE",  # Main Document Title
        "TitlePageZone-Index": 10,
        # Text and list-item
        "MainZone-P": 10,  # Standard Paragraph
        "MainZone-Lg": 4,  # List Group
        "MainZone-ListItem": 4,  # List Item
        "MainZone-Date": 10,
        "MainZone-Entry": 10,
        "MainZone-Form": 10,  # Form fields
        "MainZone-Other": 10,
        "MainZone-Signature": 10,
        "MainZone-Sp": 10,
        "MainZone-Continued": 10,
        "MarginTextZone-ManuscriptAddendum": 10,
        # FOOTNOTES
        "MarginTextZone-Notes": 2,
        "MarginTextZone-ContinuedNotes": 2,
        #  IGNORE
        "AdvertisementZone": None,
        "DigitizationArtefactZone": None,
        "DropCapitalZone": None,
        "QuireMarksZone": None,
        "StampZone": None,
        "StampZone-Sticker": None,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate LADaS on DocLayNet")
    parser.add_argument(
        "--gt", required=True, help="Path to DocLayNet COCO JSON (Validation)"
    )
    parser.add_argument(
        "--pred", required=True, help="Path to folder containing LADaS JSON files"
    )
    parser.add_argument(
        "--resize-gt-dpi",
        type=float,
        default=1.0,
        help="Factor to shrink GT to match predictions DPI",
    )
    args = parser.parse_args()

    # LOAD GROUND TRUTH
    print(f"Loading Ground Truth: {args.gt} ...")
    try:
        coco_gt = COCO(args.gt)
    except Exception as e:
        print(f"Error loading GT: {e}")
        return
    if args.resize_gt_dpi != 1.0:
        print(f"RESIZING GROUND TRUTH BY FACTOR: {args.resize_gt_dpi}")
        for ann in coco_gt.dataset["annotations"]:
            # Multiply x, y, w, h by the factor
            ann["bbox"] = [c * args.resize_gt_dpi for c in ann["bbox"]]
            # Area is 2D, so multiply by factor squared
            ann["area"] = ann["area"] * (args.resize_gt_dpi**2)
        for img in coco_gt.dataset["images"]:
            img["width"] = int(img["width"] * args.resize_gt_dpi)
            img["height"] = int(img["height"] * args.resize_gt_dpi)
        coco_gt.createIndex()
        print("   Ground Truth resized successfully.")
    hash_to_id = {}
    for img_id in coco_gt.imgs:
        info = coco_gt.imgs[img_id]
        filename = info["file_name"]
        file_hash = Path(filename).stem
        hash_to_id[file_hash] = img_id

    print(f"Scanning folder: {args.pred}")
    pred_files = glob.glob(os.path.join(args.pred, "*.json"))

    pred_files = [f for f in pred_files if "all_results" not in f]

    if not pred_files:
        print("No JSON files found!")
        return

    print(f"Found {len(pred_files)} JSON files. Processing...")

    label_map = get_ladas_to_doclaynet_map()

    final_results = []
    matched_count = 0

    skipped_classes = set()

    for p_file in pred_files:
        current_hash = Path(p_file).stem

        # Check if this hash exists in DocLayNet GT
        if current_hash not in hash_to_id:
            continue

        image_id = hash_to_id[current_hash]
        matched_count += 1
        img_info = coco_gt.imgs[image_id]
        img_height = img_info["height"]
        try:
            with open(p_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"Error reading {p_file}: {e}")
            continue

        for item in data:
            raw_label = item.get("name")

            if raw_label in label_map:
                category_id = label_map[raw_label]
                if category_id is None:
                    continue
            else:
                skipped_classes.add(raw_label)
                continue

            # Extract Box (x1, y1, x2, y2)
            box_data = item.get("box", {})
            x1 = float(box_data.get("x1", 0))
            y1 = float(box_data.get("y1", 0))
            x2 = float(box_data.get("x2", 0))
            y2 = float(box_data.get("y2", 0))

            # Convert to COCO Format (x, y, width, height)
            w = x2 - x1
            h = y2 - y1

            # Simple validation to avoid errors
            if w <= 0 or h <= 0:
                continue
            mapped_val = category_id  # This currently holds the value from your map

            # Handle Headers and Footers
            if mapped_val == "DYNAMIC":
                y_center = y1 + (h / 2)
                if y_center < (img_height * 0.10):
                    category_id = 6  # Page-header (Top 10%)
                elif y_center > (img_height * 0.90):
                    category_id = 5  # Page-footer (Bottom 10%)
                else:
                    category_id = 10  # Middle page numbers -> Text

            # Handle Title vs Section-Header
            elif mapped_val == "DYNAMIC_TITLE":
                # If MainZone-Head is in top 15% of page -> Title
                if y1 < (img_height * 0.15):
                    category_id = 11  # Title
                else:
                    category_id = 8  # Section-header

            #  Ensure it is an integer (for normal classes)
            else:
                category_id = int(mapped_val)
            #  Get Score
            score = float(item.get("confidence", 0.0))

            final_results.append(
                {
                    "image_id": image_id,
                    "category_id": category_id,
                    "bbox": [x1, y1, w, h],
                    "score": score,
                }
            )

    print(f"Matched {matched_count} files against Ground Truth.")
    print(f"Generated {len(final_results)} predictions.")

    if skipped_classes:
        print(
            f"Warning: The following classes were not mapped and skipped: {list(skipped_classes)}"
        )

    if not final_results:
        print("Error: No valid predictions generated. Check your paths.")
        return

    #  EVALUATION
    print("\nRunning COCO Evaluation...")
    coco_dt = coco_gt.loadRes(final_results)

    coco_eval = COCOeval(coco_gt, coco_dt, "bbox")
    coco_eval.evaluate()
    coco_eval.accumulate()
    coco_eval.summarize()

    # Per-Category Eval
    print("\n" + "=" * 50)
    print(f"{'CATEGORY':<20} | {'AP (IoU=.50)':<20}")
    print("-" * 50)

    cat_ids = sorted(coco_gt.getCatIds())
    cats = coco_gt.loadCats(cat_ids)

    for cat in cats:
        coco_eval_cat = COCOeval(coco_gt, coco_dt, "bbox")
        coco_eval_cat.params.catIds = [cat["id"]]

        text_trap = io.StringIO()
        sys.stdout = text_trap

        coco_eval_cat.evaluate()
        coco_eval_cat.accumulate()

        sys.stdout = sys.__stdout__  # Restore output

        if coco_eval_cat.eval["precision"] is not None:
            ap = coco_eval_cat.eval["precision"][0, :, 0, 0, 2].mean()
            ap_str = f"{ap:.3f}" if ap > -1 else "0.000"
            print(f"{cat['name']:<20} | {ap_str:<20}")


if __name__ == "__main__":
    main()
