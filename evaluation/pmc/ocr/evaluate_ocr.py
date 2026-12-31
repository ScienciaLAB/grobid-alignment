"""Score OCR text against the ground truth: CER, WER and NS.

Compares <gt_dir>/<name>.txt with <ocr_dir>/<name>.txt.

  CER  character edits / ground-truth characters
  WER  word edits / ground-truth words
  NS   1 - character edits / longer text's length


Usage:
  evaluate_ocr.py <gt_dir> <ocr_dir> --output results.json
"""

import argparse
import json
import re
import unicodedata
from pathlib import Path

from rapidfuzz.distance import Levenshtein

# zero-width characters, direction marks, byte order mark, tatweel
IGNORED = re.compile("[\u200b-\u200f\u202a-\u202e\u2060-\u2069\u061c\ufeff\u0640]")
PRESENTATION_FORMS = re.compile("[\ufb50-\ufdff\ufe70-\ufefc]")


def clean(text):
    text = PRESENTATION_FORMS.sub(
        lambda m: unicodedata.normalize("NFKC", m.group()), text
    )
    text = IGNORED.sub("", unicodedata.normalize("NFC", text))
    return " ".join(text.split())


def count_edits(gt, ocr):
    gt, ocr = clean(gt), clean(ocr)
    return {
        "char_edits": Levenshtein.distance(gt, ocr),
        "chars": len(gt),
        "longest": max(len(gt), len(ocr)),
        "word_edits": Levenshtein.distance(gt.split(), ocr.split()),
        "words": len(gt.split()),
    }


def scores(c):
    return {
        "cer": round(c["char_edits"] / c["chars"], 4),
        "wer": round(c["word_edits"] / c["words"], 4),
        "ns": round(1 - c["char_edits"] / c["longest"], 4),
    }


def main():
    ap = argparse.ArgumentParser(description="Score OCR text: CER, WER and NS.")
    ap.add_argument("gt_dir", type=Path)
    ap.add_argument("ocr_dir", type=Path)
    ap.add_argument("--output", type=Path, required=True)
    a = ap.parse_args()

    documents, missing = [], []
    for gt_file in sorted(a.gt_dir.glob("*.txt")):
        gt = gt_file.read_text(encoding="utf-8")
        if not clean(gt):
            raise SystemExit(f"empty ground truth: {gt_file}")
        ocr_file = a.ocr_dir / gt_file.name
        if ocr_file.exists():
            ocr = ocr_file.read_text(encoding="utf-8")
        else:
            ocr = ""
            missing.append(gt_file.stem)
        documents.append({"document": gt_file.stem, **count_edits(gt, ocr)})
    if not documents:
        raise SystemExit(f"no .txt files in {a.gt_dir}")
    if len(missing) == len(documents):
        raise SystemExit(f"no matching OCR output in {a.ocr_dir}")

    keys = ("char_edits", "chars", "longest", "word_edits", "words")
    total = {k: sum(d[k] for d in documents) for k in keys}
    overall = {**scores(total), "documents": len(documents), "missing": missing}
    per_document = [{"document": d["document"], **scores(d)} for d in documents]

    a.output.parent.mkdir(parents=True, exist_ok=True)
    a.output.write_text(
        json.dumps({"overall": overall, "per_document": per_document}, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"{'document':<45}{'CER':>8}{'WER':>8}{'NS':>8}")
    for d in [*per_document, {"document": "OVERALL", **overall}]:
        print(f"{d['document']:<45}{d['cer']:>8.4f}{d['wer']:>8.4f}{d['ns']:>8.4f}")
    if missing:
        print(f"{len(missing)} documents have no OCR output: {', '.join(missing)}")


if __name__ == "__main__":
    main()
