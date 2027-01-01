"""Build the body-text reference of the synthetic Arabic papers.

Reads the labelled lines in <json_dir> and writes one .txt per paper in the
format of extract_txt.py: headings on "## " lines, one paragraph per line.
Only the body is kept: no title, authors, abstracts,
keywords, tables, footnotes, page headers or numbers, and no reference list.

Usage:
  make_arabic_reference.py <json_dir> <out_dir>
"""

import argparse
import json
from pathlib import Path

REFERENCE_TITLES = ("المراجع", "المصادر", "References")
SENTENCE_END = ".؟?!:؛"


def body(lines):
    blocks = []  # [kind, block number, page, text]
    for line in lines:
        kind = line["kind"]
        if kind not in ("heading", "paragraph"):
            continue
        last = blocks[-1] if blocks else None
        same_block = last and last[:2] == [kind, line["block"]]
        # a paragraph cut by a page break gets a new block number
        continued = (
            last
            and kind == last[0] == "paragraph"
            and line["page"] != last[2]
            and last[3].rstrip()[-1] not in SENTENCE_END
        )
        if same_block or continued:
            last[1:] = [line["block"], line["page"], f"{last[3]} {line['text']}"]
        else:
            blocks.append([kind, line["block"], line["page"], line["text"]])
    out = []
    for kind, _, _, text in blocks:
        if kind == "heading":
            if any(t in text for t in REFERENCE_TITLES):
                continue
            out.append(f"## {text}")
        else:
            out += [text, ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Body-text reference of the Arabic papers")
    ap.add_argument("json_dir", type=Path)
    ap.add_argument("out_dir", type=Path)
    a = ap.parse_args()
    a.out_dir.mkdir(parents=True, exist_ok=True)
    files = sorted(a.json_dir.glob("*.json"))
    for f in files:
        lines = json.loads(f.read_text(encoding="utf-8"))["lines"]
        (a.out_dir / f"{f.stem}.txt").write_text(body(lines), encoding="utf-8")
    print(f"{len(files)} references -> {a.out_dir}")


if __name__ == "__main__":
    main()
