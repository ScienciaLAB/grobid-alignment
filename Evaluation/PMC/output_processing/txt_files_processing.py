import csv
import os
import re
from rapidfuzz import fuzz, process

def normalize_text_for_matching(text):
    text = text.lower()
    text = re.sub(r'[^a-z0-9\s]', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def get_anchor_from_gt(gt_text, n_words=7):
    """
    Takes the first N words of the first non-empty line.
    """
    lines = [l.strip() for l in gt_text.split("\n") if l.strip()]
    if lines:
        return " ".join(lines[0].split()[:n_words])
    return ""

def get_cleaned_text(model_text, anchor, threshold=80):

    model_lines = model_text.splitlines()
    best_line_idx = -1
    
    norm_anchor = normalize_text_for_matching(anchor)

    for i, line in enumerate(model_lines):
        norm_line = normalize_text_for_matching(line)
        if not norm_line: 
            continue
            
        score = fuzz.partial_ratio(norm_anchor, norm_line)
        if score >= threshold:
            best_score = score
            best_line_idx = i
            break 
            
    if best_line_idx == -1:
        return model_text

    start_idx = best_line_idx
    for i in range(best_line_idx - 1, -1, -1):
        line = model_lines[i].strip()
        if not line:
            continue
        if line.startswith("#"):
            start_idx = i
        else:
            break

    cleaned_text = "\n".join(model_lines[start_idx:])
    return cleaned_text

def trim_model_text(gt_path, model_path, n_words=7):
    if not os.path.exists(model_path):
        return False

    with open(gt_path, "r", encoding="utf-8") as f:
        gt_text = f.read()
    
    with open(model_path, "r", encoding="utf-8") as f:
        model_text = f.read()

    anchor = get_anchor_from_gt(gt_text, n_words)
    
    if not anchor:
        print(f"[WARNING] GT file empty or invalid: {os.path.basename(gt_path)}")
        return False

    cleaned_text = get_cleaned_text(model_text, anchor)

    with open(model_path, "w", encoding="utf-8") as f:
        f.write(cleaned_text)
    return True  

def process_all_files(gt_dir, model_dir, n_words=12):
    gt_files = [f for f in os.listdir(gt_dir) if f.endswith(".txt")]
    trimmed_files = []

    for gt_file in gt_files:
        gt_path = os.path.join(gt_dir, gt_file)
        model_path = os.path.join(model_dir, gt_file)
        trimmed = trim_model_text(gt_path, model_path, n_words)
        if trimmed:
            trimmed_files.append(gt_file)

    print(f"Total files trimmed: {len(trimmed_files)}")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="Trim model TXT files matching GT start, preserving headers."
    )
    parser.add_argument("--gt_dir", required=True, help="Directory with GT TXT files")
    parser.add_argument("--model_dir", required=True, help="Directory with model TXT files")
    parser.add_argument("--n_words", type=int, default=7, help="Number of words for anchor")
    args = parser.parse_args()
    
    process_all_files(args.gt_dir, args.model_dir, args.n_words)
