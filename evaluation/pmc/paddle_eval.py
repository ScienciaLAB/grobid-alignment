import argparse
import os
import json
import logging
import re
from lxml import etree
from multiprocessing import Pool, cpu_count
from tqdm import tqdm
from typing import Optional


def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )
    return logging.getLogger(__name__)


def count_jats(xml_path: str):
    """Count tables and figures in JATS XML."""
    tables = 0
    figures = 0
    try:
        parser = etree.XMLParser(recover=True)
        tree = etree.parse(xml_path, parser)
        root = tree.getroot()
        tables = len(root.xpath('.//*[local-name()="table-wrap"]'))
        figures = len(root.xpath('.//*[local-name()="fig"]'))
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Error parsing {xml_path}: {e}")
        pass
    return tables, figures


def count_tei(xml_path: str):
    """Count tables and figures in GROBID XML."""
    tables = 0
    figures = 0
    try:
        with open(xml_path, "r", encoding="utf-8") as f:
            content = f.read()
        tables = len(re.findall(r'<figure[^>]*type="table"', content))
        all_figures = len(re.findall(r"<figure\b", content))
        figures = all_figures - tables
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Error parsing {xml_path}: {e}")
        pass
    return tables, figures


def count_paddle(json_path: str):
    """Count tables and figures in PaddleOCR JSON."""
    tables = 0
    figures = 0
    try:
        with open(json_path, "r", encoding="utf-8") as f:
            areas = json.load(f)
        for area in areas:
            area_type = area.get("type", "").lower()
            if area_type == "table":
                tables += 1
            elif area_type == "figure":
                figures += 1
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Error {e}")
    return tables, figures


def evaluate_single_file(args):
    """Evaluate one document."""
    name, gt_path, grobid_path, paddle_path = args

    try:
        gt_tables, gt_figures = count_jats(gt_path)
        grobid_tables, grobid_figures = count_tei(grobid_path)
        paddle_tables, paddle_figures = count_paddle(paddle_path)

        return {
            "file": name,
            "gt_tables": gt_tables,
            "gt_figures": gt_figures,
            "grobid_tables": grobid_tables,
            "grobid_figures": grobid_figures,
            "paddle_tables": paddle_tables,
            "paddle_figures": paddle_figures,
        }, None

    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Error evaluating {name}: {e}")
        return None, name


def evaluate_all(
    gt_dir: str,
    grobid_dir: str,
    paddle_dir: str,
    output_path: str,
    max_workers: Optional[int] = None,
):
    logger = logging.getLogger(__name__)

    # Get files
    gt_files = {}
    for f in os.listdir(gt_dir):
        if f.endswith(".nxml") or f.endswith(".xml"):
            stem = f.replace(".nxml", "").replace(".xml", "")
            gt_files[stem] = os.path.join(gt_dir, f)

    grobid_files = {}
    for f in os.listdir(grobid_dir):
        if f.endswith(".xml"):
            if f.endswith(".grobid.tei.xml"):
                stem = f.replace(".grobid.tei.xml", "")
            elif f.endswith(".tei.xml"):
                stem = f.replace(".tei.xml", "")
            else:
                stem = f.replace(".xml", "")
            grobid_files[stem] = os.path.join(grobid_dir, f)

    paddle_files = {}
    for f in os.listdir(paddle_dir):
        if f.endswith(".json"):
            stem = f.replace(".json", "")
            paddle_files[stem] = os.path.join(paddle_dir, f)

    common = sorted(
        set(gt_files.keys()) & set(grobid_files.keys()) & set(paddle_files.keys())
    )

    logger.info(f"Common files: {len(common)}")

    if not common:
        logger.error("No matching files found!")
        return

    tasks = [
        (name, gt_files[name], grobid_files[name], paddle_files[name])
        for name in common
    ]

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

    total_gt_tables = sum(r["gt_tables"] for r in all_results)
    total_gt_figures = sum(r["gt_figures"] for r in all_results)
    total_paddle_tables = sum(r["paddle_tables"] for r in all_results)
    total_paddle_figures = sum(r["paddle_figures"] for r in all_results)
    total_grobid_tables = sum(r["grobid_tables"] for r in all_results)
    total_grobid_figures = sum(r["grobid_figures"] for r in all_results)

    agg = {
        "total_documents": len(all_results),
        # Just the numbers
        "tables": {
            "gt": total_gt_tables,
            "paddle": total_paddle_tables,
            "grobid": total_grobid_tables,
            "paddle_vs_gt_diff": total_paddle_tables - total_gt_tables,
            "grobid_vs_paddle_diff": total_grobid_tables - total_paddle_tables,
        },
        "figures": {
            "gt": total_gt_figures,
            "paddle": total_paddle_figures,
            "grobid": total_grobid_figures,
            "paddle_vs_gt_diff": total_paddle_figures - total_gt_figures,
            "grobid_vs_paddle_diff": total_grobid_figures - total_paddle_figures,
        },
        "n_failed": len(failed_files),
    }

    # Save
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({"aggregate": agg, "per_doc": all_results}, f, indent=2)

    # Print
    logger.info("")
    logger.info("=" * 50)
    logger.info("TABLES")
    logger.info("=" * 50)
    logger.info(f"GT:      {total_gt_tables}")
    logger.info(
        f"Paddle:  {total_paddle_tables}  (diff from GT: {total_paddle_tables - total_gt_tables:+d})"
    )
    logger.info(
        f"GROBID:  {total_grobid_tables}  (diff from Paddle: {total_grobid_tables - total_paddle_tables:+d})"
    )

    logger.info("")
    logger.info("=" * 50)
    logger.info("FIGURES")
    logger.info("=" * 50)
    logger.info(f"GT:      {total_gt_figures}")
    logger.info(
        f"Paddle:  {total_paddle_figures}  (diff from GT: {total_paddle_figures - total_gt_figures:+d})"
    )
    logger.info(
        f"GROBID:  {total_grobid_figures}  (diff from Paddle: {total_grobid_figures - total_paddle_figures:+d})"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Count tables/figures: GT vs Paddle vs GROBID"
    )
    parser.add_argument("gt_dir", help="JATS XML directory")
    parser.add_argument("grobid_dir", help="GROBID XML directory")
    parser.add_argument("paddle_dir", help="PaddleOCR JSON directory")
    parser.add_argument("--output", "-o", required=True, help="Output JSON path")
    parser.add_argument("--workers", "-w", type=int, default=None)

    args = parser.parse_args()
    setup_logging()
    evaluate_all(
        args.gt_dir, args.grobid_dir, args.paddle_dir, args.output, args.workers
    )
