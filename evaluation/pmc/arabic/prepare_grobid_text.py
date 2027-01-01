"""Get the converted GROBID text ready for scoring.

- Removes invisible characters (direction marks, zero-width characters,
  tatweel). GROBID's output has direction marks
  around the Arabic words, and the scoring scripts would count them as errors.
- Writes an empty text for the papers GROBID could not process, so that they are
  scored as failures instead of being left out.


Usage:
  prepare_grobid_text.py <reference_dir> <converted_dir> <out_dir>
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ocr"))
from evaluate_ocr import IGNORED  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Prepare GROBID text for scoring")
    ap.add_argument("reference_dir", type=Path)
    ap.add_argument("converted_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    missing = []
    for ref in sorted(a.reference_dir.glob("*.txt")):
        src = a.converted_dir / ref.name
        text = src.read_text(encoding="utf-8") if src.exists() else ""
        if not src.exists():
            missing.append(ref.stem)
        (a.out_dir / ref.name).write_text(IGNORED.sub("", text), encoding="utf-8")
    print(f"written to {a.out_dir}; no GROBID output for {len(missing)}: {missing}")


if __name__ == "__main__":
    main()
