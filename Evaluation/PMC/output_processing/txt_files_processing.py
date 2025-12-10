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
    - If header exists, take first paragraph after header and get first N words
    - If no header, take first N words of first line/paragraph
    """
    lines = [l.strip() for l in gt_text.split("\n") if l.strip()]
    for i, line in enumerate(lines):
        if line.startswith("##"):
            # Found header
            for j in range(i + 1, len(lines)):
                if lines[j]:
                    first_words = " ".join(lines[j].split()[:n_words])
                    return first_words
    if lines:
        return " ".join(lines[0].split()[:n_words])
    return ""

def find_fuzzy_anchor(model_text, anchor,THRESHOLD = 80):
    norm_model_text = normalize_text_for_matching(model_text)
    norm_anchor = normalize_text_for_matching(anchor)
    match = process.extractOne(norm_anchor, [norm_model_text], scorer=fuzz.partial_ratio)
    if match and match[1] >= THRESHOLD:
        # Approximate literal position in original text
        return model_text.lower().find(anchor.lower())
    return -1

def trim_model_text(gt_path, model_path, n_words=7):
    with open(gt_path, "r", encoding="utf-8") as f:
        gt_text = f.read()
    with open(model_path, "r", encoding="utf-8") as f:
        model_text = f.read()

    anchor = get_anchor_from_gt(gt_text, n_words)
    if not anchor:
        print(f"[WARNING] GT file empty: {os.path.basename(gt_path)}")
        return
    norm_anchor=normalize_text_for_matching(anchor)
    norm_model_text=normalize_text_for_matching(model_text)
    match_index = find_fuzzy_anchor(norm_model_text, norm_anchor)    
    if match_index == -1:
        cleaned_text = model_text
    else:
        cleaned_text = model_text[match_index:].lstrip()

    with open(model_path, "w", encoding="utf-8") as f:
        f.write(cleaned_text)

def process_all_files(gt_dir, model_dir, n_words=7):
    gt_files = [f for f in os.listdir(gt_dir) if f.endswith(".txt")]
    for gt_file in gt_files:
        gt_path = os.path.join(gt_dir, gt_file)
        model_path = os.path.join(model_dir, gt_file)
        if not os.path.exists(model_path):
            continue
        trim_model_text(gt_path, model_path, n_words)

if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(
        description="Trim model TXT files using first N words of GT, starting from first paragraph after header if exists"
    )
    parser.add_argument("--gt_dir", required=True, help="Directory with GT TXT files")
    parser.add_argument("--model_dir", required=True, help="Directory with model TXT files")
    parser.add_argument("--n_words", type=int, default=7, help="Number of first words from GT paragraph to use as anchor")
    args = parser.parse_args()
    process_all_files(args.gt_dir, args.model_dir, args.n_words)
