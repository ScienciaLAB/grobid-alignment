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
    Mapping LADaS specific classes -> DocLayNet 11 Classes

    DocLayNet IDs:
    1: Caption, 2: Footnote, 3: Formula, 4: List-item,
    5: Page-footer, 6: Page-header, 7: Picture,
    8: Section-header, 9: Table, 10: Text, 11: Title
    """
    return {
        # --- TEXT (10) ---
        "MainZone-P": 10,  # Paragraph -> Text
        "MainZone-Other": 10,  # Miscellaneous text -> Text
        "MainZone-Entry": 10,  # Index entries -> Text
        "MainZone-Date": 10,  # Dates -> Text
        "MainZone-Signature": 10,  # Signatures -> Text
        "MainZone-Continued": 10,  # "Continued..." -> Text
        "MarginTextZone-Notes": 10,  # Margin notes -> Text
        "TitlePageZone-Index": 10,  # Title page content -> Text
        "DigitizationArtefactZone": None,  # Ignore noise
        # --- SECTION HEADERS (8) ---
        "MainZone-Head": 8,
        # --- TITLES (11) ---
        "TitlePageZone": 11,  # Main Document Title
        # --- TABLES (9) ---
        "TableZone": 9,
        # --- PICTURES (7) ---
        "GraphicZone": 7,
        "FigureZone": 7,
        "GraphicZone-Part": 7,
        "GraphicZone-TextualContent": 7,  # Content inside graphic -> Picture
        # --- LISTS (4) ---
        "MainZone-ListItem": 4,  # List item -> List-item
        "MainZone-Lg": 4,  # List Group -> List-item
        # --- FORMULAS (3) ---
        "GraphicZone-Maths": 3,
        # --- CAPTIONS (1) ---
        "TableZone-Head": 1,  # Table Caption
        "FigureZone-Head": 1,  # Figure Caption
        "GraphicZone-Head": 1,  # Graphic Caption
        "GraphicZone-FigDesc": 1,  # Figure Description
        "CaptionZone": 1,
        # --- HEADERS (6) & FOOTERS (5) ---
        "RunningTitleZone": 6,  # Running Title -> Page-header
        "NumberingZone": 5,  # Page Number -> Page-footer (Standard convention)
        "FooterZone": 5,
        "HeaderZone": 6,
    }


def main():
    parser = argparse.ArgumentParser(description="Evaluate LADaS on DocLayNet")
    parser.add_argument(
        "--gt", required=True, help="Path to DocLayNet COCO JSON (Validation)"
    )
    parser.add_argument(
        "--pred", required=True, help="Path to folder containing LADaS JSON files"
    )
    args = parser.parse_args()

    # LOAD GROUND TRUTH
    print(f"Loading Ground Truth: {args.gt} ...")
    try:
        coco_gt = COCO(args.gt)
    except Exception as e:
        print(f"Error loading GT: {e}")
        return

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

        try:
            with open(p_file, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"Error reading {p_file}: {e}")
            continue

        for item in data:
            raw_label = item.get("name")

            #  Map Class Name to DocLayNet ID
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

            # 4. Get Score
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
    print(f"{'CATEGORY':<20} | {'AP (IoU=.50:.95)':<20}")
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
