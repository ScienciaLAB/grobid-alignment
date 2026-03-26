import argparse
import os
import json
import logging
import re
from lxml import etree
from multiprocessing import Pool, cpu_count
from tqdm import tqdm
from typing import Optional, List
from difflib import SequenceMatcher


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )
    return logging.getLogger(__name__)


# Extract labels and captions


def normalize_label(label: str) -> str:
    """'Table 1 :' -> '1'"""
    if not label:
        return ""
    label = label.lower().strip()
    label = re.sub(r"table\s*", "", label)
    label = re.sub(r"[:\.\s]+", "", label)
    return label


def get_jats_tables(xml_path: str) -> List[dict]:
    """Get labels and captions from JATS XML (Ground truth)."""
    tables = []
    try:
        parser = etree.XMLParser(recover=True)
        tree = etree.parse(xml_path, parser)
        root = tree.getroot()

        for table in root.xpath('.//*[local-name()="table-wrap"]'):
            label = ""
            caption = ""

            label_elem = table.find(".//label")
            if label_elem is not None and label_elem.text:
                label = label_elem.text.strip()

            caption_elem = table.find(".//caption")
            if caption_elem is not None:
                caption = " ".join(caption_elem.itertext()).strip()
                caption = re.sub(r"\s+", " ", caption)

            tables.append({"label": label, "caption": caption})
    except Exception as e:
        logging.warning(f"Error parsing JATS {xml_path}: {e}")

    return tables


def get_tei_tables(xml_path: str) -> List[dict]:
    """Get labels and captions from TEI/GROBID XML."""
    tables = []
    try:
        parser = etree.XMLParser(recover=True)
        tree = etree.parse(xml_path, parser)
        root = tree.getroot()

        for fig in root.xpath('.//*[local-name()="figure"][@type="table"]'):
            label = ""
            caption = ""

            head = fig.find(".//{*}head")
            if head is not None and head.text:
                label = head.text.strip()
            else:
                label_elem = fig.find(".//{*}label")
                if label_elem is not None and label_elem.text:
                    label = f"Table {label_elem.text.strip()}"

            figdesc = fig.find(".//{*}figDesc")
            if figdesc is not None:
                caption = " ".join(figdesc.itertext()).strip()
                caption = re.sub(r"\s+", " ", caption)

            tables.append({"label": label, "caption": caption})
    except Exception as e:
        logging.warning(f"Error parsing TEI {xml_path}: {e}")

    return tables


# Matching: Label first, then caption


def match_tables(gt_tables: List[dict], pred_tables: List[dict]):
    """
    Match GT to PRED tables.
    Phase 1: Match by normalized label
    Phase 2: Match remaining by caption similarity
    Returns: (matched_by_label, matched_by_caption, gt_remaining, pred_remaining)
    """
    matched_by_label = 0
    matched_by_caption = 0

    gt_remaining = list(gt_tables)
    pred_remaining = list(pred_tables)

    # Phase 1: Label matching
    for gt in list(gt_remaining):
        gt_norm = normalize_label(gt["label"])
        if not gt_norm:
            continue

        for pred in list(pred_remaining):
            pred_norm = normalize_label(pred["label"])
            if gt_norm == pred_norm:
                matched_by_label += 1
                gt_remaining.remove(gt)
                pred_remaining.remove(pred)
                break

    # Phase 2: Caption matching (similarity > 0.8)
    for gt in list(gt_remaining):
        if not gt["caption"]:
            continue

        best_pred = None
        best_score = 0.0

        for pred in pred_remaining:
            if not pred["caption"]:
                continue
            score = SequenceMatcher(
                None, gt["caption"].lower(), pred["caption"].lower()
            ).ratio()
            if score > 0.8 and score > best_score:
                best_pred = pred
                best_score = score

        if best_pred:
            matched_by_caption += 1
            gt_remaining.remove(gt)
            pred_remaining.remove(best_pred)

    return matched_by_label, matched_by_caption, gt_remaining, pred_remaining


# Per-Document Evaluation


def evaluate_single_file(args):
    """Evaluate one document pair."""
    logger = logging.getLogger(__name__)
    name, gt_path, pred_path = args

    try:
        gt_tables = get_jats_tables(gt_path)
        pred_tables = get_tei_tables(pred_path)

        matched_label, matched_caption, gt_remaining, pred_remaining = match_tables(
            gt_tables, pred_tables
        )

        total_matched = matched_label + matched_caption

        return {
            "file": name,
            "gt_tables": len(gt_tables),
            "pred_tables": len(pred_tables),
            "matched_by_label": matched_label,
            "matched_by_caption": matched_caption,
            "total_matched": total_matched,
            "unmatched_gt": len(gt_remaining),
            "unmatched_pred": len(pred_remaining),
            # Labels of missing/extra tables
            "missing_tables": [t["label"] or t["caption"][:50] for t in gt_remaining],
            "extra_tables": [t["label"] or t["caption"][:50] for t in pred_remaining],
        }, None

    except Exception as e:
        logger.info(f"Error evaluating {name}: {e}")
        return None, name


# Main Evaluation


def evaluate_table_folders(
    gt_dir: str, pred_dir: str, output_path: str, max_workers: Optional[int] = None
):
    logger = logging.getLogger(__name__)

    gt_files = {}
    for f in os.listdir(gt_dir):
        if f.endswith(".nxml") or f.endswith(".xml"):
            stem = f.replace(".nxml", "").replace(".xml", "")
            gt_files[stem] = os.path.join(gt_dir, f)

    pred_files = {}
    for f in os.listdir(pred_dir):
        if f.endswith(".xml"):
            if f.endswith(".grobid.tei.xml"):
                stem = f.replace(".grobid.tei.xml", "")
            elif f.endswith(".tei.xml"):
                stem = f.replace(".tei.xml", "")
            else:
                stem = f.replace(".xml", "")
            pred_files[stem] = os.path.join(pred_dir, f)

    common = sorted(set(gt_files.keys()) & set(pred_files.keys()))
    logger.info(f"Found {len(common)} common files")

    if not common:
        logger.error("No matching files found!")
        return

    tasks = [(name, gt_files[name], pred_files[name]) for name in common]

    if max_workers is None:
        max_workers = max(1, cpu_count() - 2)

    all_results = []
    failed_files = []

    with Pool(max_workers) as pool:
        for result, failed in tqdm(
            pool.imap_unordered(evaluate_single_file, tasks), total=len(tasks)
        ):
            if failed:
                failed_files.append(failed)
            else:
                all_results.append(result)

    if not all_results:
        logger.error("No successful evaluations.")
        return

    # Aggregate
    total_gt = sum(r["gt_tables"] for r in all_results)
    total_pred = sum(r["pred_tables"] for r in all_results)
    total_matched_label = sum(r["matched_by_label"] for r in all_results)
    total_matched_caption = sum(r["matched_by_caption"] for r in all_results)
    total_matched = sum(r["total_matched"] for r in all_results)
    total_unmatched_gt = sum(r["unmatched_gt"] for r in all_results)
    total_unmatched_pred = sum(r["unmatched_pred"] for r in all_results)

    recall = total_matched / total_gt if total_gt > 0 else 0.0
    precision = total_matched / total_pred if total_pred > 0 else 0.0
    f1 = (
        (2 * precision * recall / (precision + recall))
        if (precision + recall) > 0
        else 0.0
    )

    perfect_matches = sum(
        1 for r in all_results if r["unmatched_gt"] == 0 and r["unmatched_pred"] == 0
    )

    agg = {
        "total_documents": len(all_results),
        "total_gt_tables": total_gt,
        "total_pred_tables": total_pred,
        "matched_by_label": total_matched_label,
        "matched_by_caption": total_matched_caption,
        "total_matched": total_matched,
        "unmatched_gt": total_unmatched_gt,
        "unmatched_pred": total_unmatched_pred,
        "table_recall": round(recall, 4),
        "table_precision": round(precision, 4),
        "table_f1": round(f1, 4),
        "docs_perfect_match": perfect_matches,
        "perfect_match_rate": round(perfect_matches / len(all_results), 4),
        "n_failed": len(failed_files),
    }

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({"aggregate": agg, "per_doc": all_results}, f, indent=2)

    logger.info("=" * 50)
    logger.info("TABLE DETECTION RESULTS")
    logger.info("=" * 50)
    logger.info(json.dumps(agg, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Table detection evaluation")
    parser.add_argument("gt_dir", help="JATS XML directory (ground truth)")
    parser.add_argument("pred_dir", help="TEI XML directory (GROBID output)")
    parser.add_argument("--output", "-o", required=True, help="Output JSON path")
    parser.add_argument("--workers", "-w", type=int, default=None)

    args = parser.parse_args()
    setup_logging()
    evaluate_table_folders(args.gt_dir, args.pred_dir, args.output, args.workers)
