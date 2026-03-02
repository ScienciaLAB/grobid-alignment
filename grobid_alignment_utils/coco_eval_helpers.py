import io
import sys

from pycocotools.cocoeval import COCOeval


def resize_gt_annotations(coco_gt, factor):
    """Resize ground truth bounding boxes and image dimensions by the given factor."""
    for ann in coco_gt.dataset["annotations"]:
        ann["bbox"] = [c * factor for c in ann["bbox"]]
        ann["area"] = ann["area"] * (factor**2)
    for img in coco_gt.dataset["images"]:
        img["width"] = int(img["width"] * factor)
        img["height"] = int(img["height"] * factor)
    coco_gt.createIndex()


def per_category_evaluation(coco_gt, coco_dt):
    """Run per-category COCO evaluation and print results."""
    cat_ids = sorted(coco_gt.getCatIds())
    cats = coco_gt.loadCats(cat_ids)

    for cat in cats:
        coco_eval_cat = COCOeval(coco_gt, coco_dt, "bbox")
        coco_eval_cat.params.catIds = [cat["id"]]

        text_trap = io.StringIO()
        sys.stdout = text_trap

        coco_eval_cat.evaluate()
        coco_eval_cat.accumulate()

        sys.stdout = sys.__stdout__

        if coco_eval_cat.eval["precision"] is not None:
            ap = coco_eval_cat.eval["precision"][0, :, 0, 0, 2].mean()
            ap_str = f"{ap:.3f}" if ap > -1 else "0.000"
            print(f"{cat['name']:<20} | {ap_str:<20}")


def compute_iou(box_a, box_b):
    """Compute Intersection over Union for two COCO-format boxes [x, y, w, h]."""
    x_a = max(box_a[0], box_b[0])
    y_a = max(box_a[1], box_b[1])
    x_b = min(box_a[0] + box_a[2], box_b[0] + box_b[2])
    y_b = min(box_a[1] + box_a[3], box_b[1] + box_b[3])

    inter_area = max(0, x_b - x_a) * max(0, y_b - y_a)

    box_a_area = box_a[2] * box_a[3]
    box_b_area = box_b[2] * box_b[3]

    iou = inter_area / float(box_a_area + box_b_area - inter_area)
    return iou
