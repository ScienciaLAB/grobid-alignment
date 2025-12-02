import argparse
from datetime import timedelta
import os
import re
import json
import logging
import time
import unicodedata
from difflib import SequenceMatcher
from nltk.translate.bleu_score import sentence_bleu, SmoothingFunction
from rouge_score import rouge_scorer
from tqdm import tqdm
from scipy.stats import kendalltau

import re
from scipy.stats import kendalltau
OUT_DIR = "../../../data/evaluation/output/eval_results"    

# --- Logging Setup ---
def setup_logging(out_dir): 
    os.makedirs(out_dir, exist_ok=True)
    log_file = os.path.join(out_dir, "evaluation.log")
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler() 
        ]
    )
    logger = logging.getLogger(__name__)
    return logger

def normalize_text(t: str, lowercase=True, remove_citations=True) -> str:
    """Normalizes text for comparison."""
    logger = logging.getLogger(__name__)
    try:
        t = unicodedata.normalize("NFKC", t)
        if lowercase:
            t = t.lower()
        if remove_citations:
            t = re.sub(r"\[\d+(?:,\s*\d+)*\]", "", t) 
            t = re.sub(r"\(ref\.\s*\d+\)", "", t)    
        t = re.sub(r"\s+", " ", t) 
        return t.strip()
    except Exception as e:
        logger.error(f"Error normalizing text: {e}")
        return t 
def format_seconds(seconds):
    return str(timedelta(seconds=int(seconds)))
def normalize_section_title(title: str) -> str:
    # Remove brackets and hashes
    title = re.sub(r'[\[\]#]', '', title)
    # Remove leading numbering (1., 2.1., etc.)
    title = re.sub(r'^\s*\d+(\.\d+)*\s*\.\s*', '', title)
    return title.strip().lower()

def reading_order_score(gt_text: str, pred_text: str, level="section") -> float:
    if level == "section":
        gt_units = re.findall(r"^\[.*?\]|^##\s.*$", gt_text, flags=re.MULTILINE)
        pred_units = re.findall(r"^\[.*?\]|^##\s.*$", pred_text, flags=re.MULTILINE)
    else:
        gt_units = [p.strip() for p in gt_text.split("\n\n") if p.strip()]
        pred_units = [p.strip() for p in pred_text.split("\n\n") if p.strip()]

    gt_clean = [normalize_section_title(u) for u in gt_units]
    pred_clean = [normalize_section_title(u) for u in pred_units]

    #print(f"gt_clean: {gt_clean}")
    #print(f"pred_clean: {pred_clean}")
    order_gt, order_pred = [], []
    for i, g in enumerate(gt_clean):
        for j, p in enumerate(pred_clean):
            if g == p:
                order_gt.append(i)
                order_pred.append(j)
                break

    #print(f"gt_order: {order_gt}")
    #print(f"pred_order: {order_pred}")

    if len(order_gt) < 2:
        return 0.0

    tau, _ = kendalltau(order_gt, order_pred)
    return tau if tau is not None else 0.0

def clean_section_titles(text: str) -> str:
    # Remove lines starting with '## ' (Grobid)
    text = re.sub(r"^##\s.*$", "", text, flags=re.MULTILINE)
    # Remove lines like [Section] (XML)
    text = re.sub(r"^\[.*?\]$", "", text, flags=re.MULTILINE)
    return text.strip()
def normalized_edit_distance(a: str, b: str) -> float:
    """Return 1 - normalized Levenshtein distance """
    if not a and not b:
        return 1.0
    try:
        matcher = SequenceMatcher(None, a, b)
        return matcher.ratio()
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.warning(f"Error calculating edit distance: {e}. Returning 0.0.")
        return 0.0


def evaluate_pair(gt_text: str, pred_text: str, file_name: str = "unknown"):
    """Evaluate a single pair of GT and predicted texts."""
    logger = logging.getLogger(__name__)
    try:
        ro_score = reading_order_score(gt_text, pred_text)
        gt_text = clean_section_titles(gt_text)
        pred_text = clean_section_titles(pred_text)

        gt = normalize_text(gt_text)
        pr = normalize_text(pred_text)
        smooth = SmoothingFunction().method1
        rouge = rouge_scorer.RougeScorer(['rougeL'], use_stemmer=True)

        # Calculate metrics
        bleu = sentence_bleu([gt.split()], pr.split(), smoothing_function=smooth)
        rouge_l = rouge.score(gt, pr)['rougeL'].fmeasure
        

        ned = normalized_edit_distance(gt, pr)
        em = 1.0 if gt == pr else 0.0

        logger.info(f"Evaluated {file_name}: NED={ned:.4f}, BLEU={bleu:.4f}, ROUGE-L={rouge_l:.4f}")

        return {"ned": ned, "bleu": bleu, "rouge_l": rouge_l, "em": em,    "reading_order": ro_score}
    except Exception as e:
        logger.error(f"Error evaluating pair for file '{file_name}': {e}", exc_info=True)
        return {"ned": 0.0, "bleu": 0.0, "rouge_l": 0.0, "em": 0.0}



def evaluate_text_folders(gt_dir, pred_dir, out_dir,out_file):
    logger = logging.getLogger(__name__)
    logger.info("--- Starting Text Extraction Evaluation ---")
    logger.info(f"GT Directory: {gt_dir}")
    logger.info(f"Pred Directory: {pred_dir}")
    logger.info(f"Output Directory: {out_dir}")
    
    os.makedirs(out_dir, exist_ok=True)
    # Start timing
    start_time = time.perf_counter()
    try:
        gt_files = {os.path.splitext(f)[0]: os.path.join(gt_dir, f)
                    for f in os.listdir(gt_dir) if f.endswith(".txt")}
        pred_files = {os.path.splitext(f)[0]: os.path.join(pred_dir, f)
                      for f in os.listdir(pred_dir) if f.endswith(".txt")}
    except FileNotFoundError as e:
        logger.error(f"Directory not found: {e}")
        return
    except Exception as e:
        logger.error(f"Error listing directories: {e}")
        return

    common = sorted(set(gt_files.keys()) & set(pred_files.keys()))
    missing_in_pred = sorted(set(gt_files.keys()) - set(pred_files.keys()))
    missing_in_gt = sorted(set(pred_files.keys()) - set(gt_files.keys()))

    logger.info(f" Found {len(common)} matching files.")
    if missing_in_pred:
        logger.warning(f"  Files in GT but missing in Pred: {missing_in_pred[:5]}...") 
    if missing_in_gt:
        logger.warning(f" Files in Pred but missing in GT: {missing_in_gt[:5]}...") # Log first 5

    if not common:
        logger.error("No matching files found for evaluation.")
        return

    all_results = []
    failed_files = [] 
    for name in tqdm(common, desc="Evaluating", unit="file"):
        try:
            with open(gt_files[name], "r", encoding="utf-8") as f1:
                gt_text = f1.read()
            with open(pred_files[name], "r", encoding="utf-8") as f2:
                pred_text = f2.read()
            
            metrics = evaluate_pair(gt_text, pred_text, file_name=name)
            metrics["file"] = name
            all_results.append(metrics)
            
        except FileNotFoundError as e:
            logger.error(f"File not found during evaluation for '{name}': {e}")
            failed_files.append(name)
        except Exception as e:
            logger.error(f"Unexpected error evaluating '{name}': {e}", exc_info=True)
            failed_files.append(name) 

    if not all_results:
        logger.error("No results were successfully calculated.")
        return

    if failed_files:
        logger.warning(f"Evaluation failed for {len(failed_files)} files: {failed_files}")

    logger.info(f"Calculating aggregate metrics for {len(all_results)} files...")
    agg = {
        "avg_ned": sum(r["ned"] for r in all_results) / len(all_results),
        "avg_bleu": sum(r["bleu"] for r in all_results) / len(all_results),
        "avg_rouge_l": sum(r["rouge_l"] for r in all_results) / len(all_results),
        "avg_em": sum(r["em"] for r in all_results) / len(all_results),
        "avg_reading_order": sum(r["reading_order"] for r in all_results) / len(all_results),
        "n_docs_evaluated": len(all_results),
        "n_docs_failed": len(failed_files),
        "total_docs_found": len(common)
    }
    # --- Stop timing and report runtime ---
    end_time = time.perf_counter()
    total_time = end_time - start_time
    avg_time = total_time / len(common) if common else 0

    logger.info("=======================================")
    logger.info(f" Evaluation completed for {len(all_results)} documents")
    logger.info(f" Total runtime: {format_seconds(total_time)} ({total_time:.2f} seconds)")
    logger.info(f" Average time per document: {format_seconds(avg_time)} ({avg_time:.2f} seconds)")
    logger.info("=======================================")

    if out_file and out_dir:
        results_file = os.path.join(out_dir, out_file)
        try:
            with open(results_file, "w", encoding="utf-8") as f:
                json.dump({"aggregate": agg, "per_doc": all_results}, f, indent=2)
            logger.info(f"✅ Results saved to {results_file}")
        except Exception as e:
            logger.error(f"❌ Error saving results to {results_file}: {e}")

    logger.info("\n--- Evaluation Summary ---")
    logger.info(json.dumps(agg, indent=2))
    logger.info("--- Evaluation Complete ---")


if __name__ == "__main__":
    logger = setup_logging(OUT_DIR)
    parser = argparse.ArgumentParser(
        description="Extract full body text from PMC JATS XML files"
    )
    parser.add_argument("xml_txt_dir", help="Path to directory containing txt files extracted from xml files")
    parser.add_argument("grobid_txt_dir", help="Path to directory where text files extracted from grobid outputs")
    parser.add_argument(
    "--out_file",
    help="Name of the output JSON file"
        )

    args = parser.parse_args()

    evaluate_text_folders(args.xml_txt_dir, args.grobid_txt_dir, OUT_DIR, args.out_file)
