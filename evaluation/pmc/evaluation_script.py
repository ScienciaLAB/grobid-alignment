import argparse
import math
import os
import re
import json
import logging
from rapidfuzz.distance import Levenshtein
from difflib import SequenceMatcher
from rouge_score import rouge_scorer
from tqdm import tqdm
from scipy.stats import kendalltau
from multiprocessing import Pool, cpu_count

from grobid_alignment_utils.text_normalization import (
    normalize_text_full as normalize_text,
    normalize_section_title,
)

# Per-process cached RougeScorer, initialized once per worker
_rouge = None
_use_rapidfuzz = False


def _init_worker(use_rapidfuzz=False):
    global _rouge, _use_rapidfuzz
    _rouge = rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
    _use_rapidfuzz = use_rapidfuzz


# Round floats to 4 digits after the decimal point
def format_floats(d):
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = float(f"{v:.4f}")
    return d


#  Logging
def setup_logging(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[logging.StreamHandler()],
    )
    return logging.getLogger(__name__)


#  Metrics
def normalized_similarity(a: str, b: str) -> float:
    """
    Normalized Similarity using Levenshtein distance.
    Returns:
        1.0 = identical (HIGHER is better ↑)
        0.0 = completely different
    """
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    try:
        if _use_rapidfuzz:
            return Levenshtein.normalized_similarity(a, b)
        return SequenceMatcher(None, a, b).ratio()
    except Exception:
        return 0.0


def normalized_edit_distance(a: str, b: str) -> float:
    """
    Normalized distance = 1 - normalized_similarity, i.e. the complement of the
    similarity above. rapidfuzz path: Levenshtein.normalized_distance. stdlib
    path: 1 - SequenceMatcher.ratio() (NOT an edit distance — same measure as
    normalized_similarity, just flipped).

    Returns:
        0.0 = identical (LOWER is better ↓)
        1.0 = completely different
    """
    if not a and not b:
        return 0.0
    if not a or not b:
        return 1.0

    try:
        if _use_rapidfuzz:
            return Levenshtein.normalized_distance(a, b)
        return 1.0 - SequenceMatcher(None, a, b).ratio()
    except Exception:
        return 1.0


def token_precision_recall_f1(gt: str, pred: str):
    gt_tokens = gt.split()
    pred_tokens = pred.split()
    gt_set = set(gt_tokens)
    pred_set = set(pred_tokens)
    tp = len(gt_set & pred_set)
    fp = len(pred_set - gt_set)
    fn = len(gt_set - pred_set)
    precision = tp / (tp + fp) if tp + fp > 0 else 0.0
    recall = tp / (tp + fn) if tp + fn > 0 else 0.0
    f1 = (
        (2 * precision * recall / (precision + recall))
        if (precision + recall) > 0
        else 0.0
    )
    return precision, recall, f1


def rouge_l_score(gt: str, pred: str) -> float:
    scorer = _rouge or rouge_scorer.RougeScorer(["rougeL"], use_stemmer=True)
    return scorer.score(gt, pred)["rougeL"].fmeasure


def coverage_lcs(gt: str, pred: str) -> float:
    if len(gt) == 0:
        return 0.0
    if _use_rapidfuzz:
        from rapidfuzz.distance import LCSseq

        lcs_len = LCSseq.similarity(gt, pred)
    else:
        matcher = SequenceMatcher(None, gt, pred)
        lcs_len = sum(block.size for block in matcher.get_matching_blocks())
    return lcs_len / len(gt)


## Heading level reading order
def header_reading_order_score(gt_text: str, pred_text: str) -> float:
    """
    Computes reading order similarity using Kendall tau.
    Handles missing or extra headings by penalizing the score.
    """
    # Extract headings
    gt_units = re.findall(r"^\[.*?\]|^##\s.*$", gt_text, flags=re.MULTILINE)
    pred_units = re.findall(r"^\[.*?\]|^##\s.*$", pred_text, flags=re.MULTILINE)

    # Normalize
    gt_clean = [normalize_section_title(u) for u in gt_units]
    pred_clean = [normalize_section_title(u) for u in pred_units]

    # All unique headings
    all_headings = list(dict.fromkeys(gt_clean + pred_clean))

    # Map headings to positions (missing = len(all_headings))
    gt_positions = [
        gt_clean.index(h) if h in gt_clean else len(all_headings) for h in all_headings
    ]
    pred_positions = [
        pred_clean.index(h) if h in pred_clean else len(all_headings)
        for h in all_headings
    ]

    # If too few matched headings, return 0
    if len(all_headings) < 2:
        return 0.0

    tau, _ = kendalltau(gt_positions, pred_positions)
    if tau is None or math.isnan(tau):
        return 0.0
    return tau


## paragraph level reading order
# split txtfiles into paragraphs by header sections
def split_paragraphs_by_header(text: str):
    blocks = re.split(r"(## .*?\n)", text)
    paragraphs = []
    current = ""

    for b in blocks:
        if b.startswith("## "):
            if current.strip():
                paragraphs.append(current.strip())
            current = ""
        else:
            current += b
    if current.strip():
        paragraphs.append(current.strip())
    # Normalize and filter short blocks
    return [normalize_text(p) for p in paragraphs if len(normalize_text(p)) > 30]


def paragraph_fingerprint(p: str, n_words=8) -> str:
    """
    A fingerprint is defined as the first `n_words` of the paragraph.
    This is used to represent the paragraph in a concise way when
    comparing paragraph sequences for reading order evaluation.

    Parameters:
        p (str): The paragraph text.
        n_words (int, optional): Number of words to include in the fingerprint.
                                 Defaults to 8.
    Returns:
        str: A string containing the first `n_words` of the paragraph.
    """
    return " ".join(p.split()[:n_words])


def paragraph_lcs_score(gt_text: str, pred_text: str):
    """
    Compute a paragraph-level reading order score between ground-truth and predicted texts.

    The function splits texts into paragraphs, creates fingerprints of each paragraph,
    and uses the Longest Common Subsequence (LCS) to measure how well the predicted
    paragraph order matches the ground truth. A length penalty adjusts for differing
    number of paragraphs.

    Parameters:
        gt_text (str): Ground-truth text.
        pred_text (str): Predicted text.

    Returns:
        Tuple[float, int, int]:
            - score (float): Reading order score (0.0 to 1.0).
            - gt_len (int): Number of paragraphs in ground-truth text.
            - pred_len (int): Number of paragraphs in predicted text.
    """
    gt_paras = [paragraph_fingerprint(p) for p in split_paragraphs_by_header(gt_text)]
    pred_paras = [
        paragraph_fingerprint(p) for p in split_paragraphs_by_header(pred_text)
    ]
    gt_len = len(gt_paras)
    pred_len = len(pred_paras)
    if gt_len == 0:
        return (1.0, gt_len, pred_len) if pred_len == 0 else (0.0, gt_len, pred_len)
    if pred_len == 0:
        return 0.0, gt_len, pred_len

    matcher = SequenceMatcher(None, gt_paras, pred_paras)
    lcs_len = sum(b.size for b in matcher.get_matching_blocks())
    order_score = lcs_len / gt_len
    length_penalty = min(gt_len, pred_len) / max(gt_len, pred_len)
    return order_score * length_penalty, gt_len, pred_len


def word_error_rate(gt: str, pred: str) -> float:
    """
    Calculate Word Error Rate (WER).
    WER = (Substitutions + Deletions + Insertions) / Total Words in GT
    Lower is better. 0 = perfect, 1 = 100% errors.
    """
    gt_words = gt.split()
    pred_words = pred.split()

    if len(gt_words) == 0:
        return 0.0 if len(pred_words) == 0 else 1.0

    if _use_rapidfuzz:
        from rapidfuzz.distance import Levenshtein

        opcodes = Levenshtein.opcodes(gt_words, pred_words)
    else:
        opcodes = SequenceMatcher(None, gt_words, pred_words).get_opcodes()

    substitutions = 0
    deletions = 0
    insertions = 0

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "replace":
            substitutions += max(i2 - i1, j2 - j1)
        elif tag == "delete":
            deletions += i2 - i1
        elif tag == "insert":
            insertions += j2 - j1

    wer = (substitutions + deletions + insertions) / len(gt_words)
    return min(wer, 1.0)


def character_error_rate(gt: str, pred: str) -> float:
    """
    Calculate Character Error Rate (CER).
    CER = (Substitutions + Deletions + Insertions) / Total Characters in GT
    Lower is better. 0 = perfect, 1 = 100% errors.
    """
    if len(gt) == 0:
        return 0.0 if len(pred) == 0 else 1.0

    if _use_rapidfuzz:
        from rapidfuzz.distance import Levenshtein

        opcodes = Levenshtein.opcodes(gt, pred)
    else:
        opcodes = SequenceMatcher(None, gt, pred).get_opcodes()

    substitutions = 0
    deletions = 0
    insertions = 0

    for tag, i1, i2, j1, j2 in opcodes:
        if tag == "replace":
            substitutions += max(i2 - i1, j2 - j1)
        elif tag == "delete":
            deletions += i2 - i1
        elif tag == "insert":
            insertions += j2 - j1

    cer = (substitutions + deletions + insertions) / len(gt)
    return min(cer, 1.0)


def clean_section_titles(text: str) -> str:
    text = re.sub(r"^##\s.*$", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\[.*?\]$", "", text, flags=re.MULTILINE)
    return text.strip()


# Per Pair Evaluation
def evaluate_pair(gt_text: str, pred_text: str, file_name: str = "unknown"):
    gt_text_raw = clean_section_titles(gt_text)
    pred_text_raw = clean_section_titles(pred_text)
    # standard metrics on the whole text
    gt = normalize_text(gt_text_raw)
    pr = normalize_text(pred_text_raw)
    sim = normalized_similarity(gt, pr)
    ned = normalized_edit_distance(gt, pr)
    precision, recall, f1 = token_precision_recall_f1(gt, pr)
    rouge_l = rouge_l_score(gt, pr)
    header_re_order = header_reading_order_score(gt_text, pred_text)
    para_re_order, gt_para_len, pred_para_len = paragraph_lcs_score(gt_text, pred_text)

    # WER and CER
    wer = word_error_rate(gt, pr)
    cer = character_error_rate(gt, pr)
    # print(
    #     f"[PARA DEBUG] File: {file_name} | "
    #     f"GT paragraphs: {gt_para_len} | "
    #     f"PRED paragraphs: {pred_para_len} | "
    #     f"Paragraph order score: {para_re_order:.4f}"
    # )

    coverage = coverage_lcs(gt, pr)
    return {
        "normalized_similarity": sim,
        "ned": ned,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "rouge_l": rouge_l,
        "header_re_order": header_re_order,
        "paragraph_re_order": para_re_order,
        "coverage": coverage,
        "file": file_name,
        # Error rate metrics
        "wer": wer,
        "cer": cer,
    }


#  Multiprocessing Helper
def evaluate_single_file(args):
    name, gt_path, pred_path = args
    try:
        with open(gt_path, "r", encoding="utf-8") as f1:
            gt_text = f1.read()
        with open(pred_path, "r", encoding="utf-8") as f2:
            pred_text = f2.read()
        metrics = evaluate_pair(gt_text, pred_text, file_name=name)
        return metrics, None
    except Exception as e:
        logging.getLogger(__name__).error(f"Error evaluating {name}: {e}")
        return None, name


# Folder Evaluation
def evaluate_text_folders(
    gt_dir, pred_dir, output_path, max_workers=None, use_rapidfuzz=False
):
    logger = logging.getLogger(__name__)
    gt_files = {
        os.path.splitext(f)[0]: os.path.join(gt_dir, f)
        for f in os.listdir(gt_dir)
        if f.endswith(".txt")
    }
    pred_files = {
        os.path.splitext(f)[0]: os.path.join(pred_dir, f)
        for f in os.listdir(pred_dir)
        if f.endswith(".txt")
    }
    if max_workers is None:
        max_workers = max(1, cpu_count() - 2)  # Leave 2 cores free by default
    common = sorted(set(gt_files) & set(pred_files))
    logger.info(f"Found {len(common)} common files for evaluation.")

    tasks = [(name, gt_files[name], pred_files[name]) for name in common]

    all_results = []
    failed_files = []

    if use_rapidfuzz:
        logger.info("Using rapidfuzz for faster computation")
    logger.info(f"Using {max_workers}/{cpu_count()} CPU cores for evaluation")

    with Pool(max_workers, initializer=_init_worker, initargs=(use_rapidfuzz,)) as pool:
        for metrics, failed in tqdm(
            pool.imap_unordered(evaluate_single_file, tasks), total=len(tasks)
        ):
            if failed is not None:
                failed_files.append(failed)
            else:
                all_results.append(metrics)

    if not all_results:
        logger.error("No successful evaluations.")
        return

    all_results = [format_floats(r) for r in all_results]

    # Format aggregated results
    agg = {
        key: float(f"{sum(r[key] for r in all_results) / len(all_results):.4f}")
        for key in [
            "normalized_similarity",
            "ned",
            "precision",
            "recall",
            "f1",
            "rouge_l",
            "header_re_order",
            "paragraph_re_order",
            "coverage",
            # Error rate metrics
            "wer",
            "cer",
        ]
    }
    agg["n_docs"] = len(all_results)
    agg["n_docs_failed"] = len(failed_files)
    agg["total_docs"] = len(common)

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump({"aggregate": agg, "per_doc": all_results}, f, indent=2)

    logger.info("Evaluation completed.")
    logger.info(json.dumps(agg, indent=2))
    if failed_files:
        logger.warning(
            f"Evaluation failed for {len(failed_files)} files: {failed_files}"
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate text extraction outputs.")
    parser.add_argument("xml_txt_dir", help="Directory with GT text files")
    parser.add_argument("grobid_txt_dir", help="Directory with predicted text files")
    parser.add_argument(
        "--output",
        required=True,
        help="Full file path where evaluation results will be saved. Must NOT exist, and must not be a directory.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=None,
        help="Number of parallel workers (default: CPU count - 2)",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Use rapidfuzz for faster metric computation (results may differ slightly)",
    )
    args = parser.parse_args()
    log_dir = os.path.dirname(args.output) or "."
    logger = setup_logging(log_dir)
    evaluate_text_folders(
        args.xml_txt_dir,
        args.grobid_txt_dir,
        args.output,
        args.workers,
        use_rapidfuzz=args.fast,
    )
