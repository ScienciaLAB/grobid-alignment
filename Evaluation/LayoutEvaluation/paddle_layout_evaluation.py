import json
import os
import glob
import argparse
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval


def get_unified_to_doclaynet_map():
    """
    MAPS PADDLE 23 CLASSES -> DOCLAYNET 11 CLASSES

    DocLayNet IDs:
    1: Caption, 2: Footnote, 3: Formula, 4: List-item,
    5: Page-footer, 6: Page-header, 7: Picture,
    8: Section-header, 9: Table, 10: Text, 11: Title
    """
    return {
        # --- HEADERS & FOOTERS ---
        "header": 6,
        "footer": 5,
        "footer_image": 5,
        "number": 5,
        # --- TEXT & SECTIONS ---
        "text": 10,
        "paragraph_title": 8,  # Map to Section-header
        "doc_title": 11,  # Map to Title
        "abstract": 10,  # Map Abstract to Text
        "content": 10,  # Map TOC to Text
        "aside_text": 10,  # Map Sidebar to Text
        "algorithm": 10,  # Map Code to Text
        # --- IMAGES & FIGURES ---
        "image": 7,  # Map to Picture
        "figure": 7,
        "chart": 7,  # Map Chart to Picture
        "seal": 7,  # Map Seal to Picture
        "header_image": 7,
        # --- CAPTIONS ---
        "figure_title": 1,  # Map to Caption
        "table_title": 1,  # Map to Caption
        "chart_title": 1,  # Map to Caption
        # --- TABLES ---
        "table": 9,
        # --- FORMULAS ---
        "formula": 3,
        "formula_number": 3,
        # --- REFERENCES ---
        "reference": 4,  # DocLayNet usually treats Ref list items as 'Text' or 'List-item'
        # Since Paddle detects the whole block, mapping to Text is safer.
        # --- FOOTNOTES ---
        "footnote": 2,
    }


def compute_iou(boxA, boxB):
    # boxA = [x, y, w, h]
    # Determine the (x, y)-coordinates of the intersection rectangle
    xA = max(boxA[0], boxB[0])
    yA = max(boxA[1], boxB[1])
    xB = min(boxA[0] + boxA[2], boxB[0] + boxB[2])
    yB = min(boxA[1] + boxA[3], boxB[1] + boxB[3])

    # Compute the area of intersection rectangle
    interArea = max(0, xB - xA) * max(0, yB - yA)

    # Compute the area of both the prediction and ground-truth rectangles
    boxAArea = boxA[2] * boxA[3]
    boxBArea = boxB[2] * boxB[3]

    # Compute the intersection over union
    iou = interArea / float(boxAArea + boxBArea - interArea)
    return iou


def main():
    # SETUP ARGUMENTS
    parser = argparse.ArgumentParser(
        description="Evaluate Paddle 23-Class Model on DocLayNet"
    )
    parser.add_argument(
        "--gt", type=str, required=True, help="Path to DocLayNet COCO JSON (Validation)"
    )
    parser.add_argument(
        "--pred", type=str, required=True, help="Path to root folder of Paddle results"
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
        print(f"Error loading GT file: {e}")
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

        # 3. Refresh COCO Index so it sees the new coordinates
        coco_gt.createIndex()
        print("   Ground Truth resized successfully.")
    # Create filename lookup: "hash.png" -> image_id
    filename_to_id = {}
    for img_id in coco_gt.imgs:
        file_info = coco_gt.imgs[img_id]
        filename_to_id[file_info["file_name"]] = img_id

    # PROCESS PREDICTIONS
    print(f"Scanning for predictions in: {args.pred}")
    # Find all json files recursively
    pred_files = glob.glob(os.path.join(args.pred, "**", "*.json"), recursive=True)

    if not pred_files:
        print("No JSON files found! Check your path.")
        return

    print(f"Found {len(pred_files)} prediction files. Processing...")

    label_map = get_unified_to_doclaynet_map()
    final_results = []
    matched_files = 0

    for p_file in pred_files:
        try:
            with open(p_file, "r") as f:
                data = json.load(f)
        except Exception as e:
            print(f"Error reading file {p_file}: {e}")
            continue

        # Get filename from 'input_path' inside the JSON
        full_path = data.get("input_path", "")
        base_filename = os.path.basename(full_path)

        # Match to DocLayNet ID
        if base_filename not in filename_to_id:
            continue  # Skip images not in the GT validation set

        image_id = filename_to_id[base_filename]
        matched_files += 1

        # Process Boxes
        for box in data.get("boxes", []):
            label = box["label"].lower().strip()

            # MAP THE LABEL
            if label in label_map:
                category_id = label_map[label]
            else:
                # If label isn't in our map, skip it
                continue

            # CONVERT COORDINATES
            # Paddle: [xmin, ymin, xmax, ymax]
            # COCO:   [xmin, ymin, w, h]
            c = box["coordinate"]
            x, y = c[0], c[1]
            w = c[2] - c[0]
            h = c[3] - c[1]

            final_results.append(
                {
                    "image_id": image_id,
                    "category_id": category_id,
                    "bbox": [x, y, w, h],
                    "score": box["score"],
                }
            )

    print(f"Matched {matched_files} files.")
    print(f"Generated {len(final_results)} predictions.")

    #  RUN EVALUATION
    if not final_results:
        print("Error: No valid predictions generated. Check your paths/filenames.")
        return

    coco_dt = coco_gt.loadRes(final_results)

    print("\nRunning COCO Evaluation...")
    coco_eval = COCOeval(coco_gt, coco_dt, "bbox")
    coco_eval.evaluate()
    coco_eval.accumulate()
    coco_eval.summarize()

    print("\nDetailed Performance per Category:")
    # Get all category IDs from the GT
    cat_ids = sorted(coco_gt.getCatIds())
    cats = coco_gt.loadCats(cat_ids)

    # Run evaluation per category
    for cat in cats:
        # subset results to this specific category
        coco_eval_cat = COCOeval(coco_gt, coco_dt, "bbox")
        coco_eval_cat.params.catIds = [cat["id"]]
        coco_eval_cat.evaluate()
        coco_eval_cat.accumulate()
        print(
            f"Category: {cat['name']:<15} | AP: {coco_eval_cat.eval['precision'][0, :, 0, 0, 2].mean():.3f}"
        )


if __name__ == "__main__":
    main()
