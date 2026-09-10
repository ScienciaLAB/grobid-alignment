import os
import json
import glob
import argparse

from grobid_alignment_utils.latex_normalization import normalize_latex
from grobid_alignment_utils.text_normalization import normalize_header

# Headers to exclude: metadata (keywords), abstract and references.
# Compared against normalize_header() output (uppercase, stripped of numbering).
EXCLUDED_HEADERS = {"REFERENCES", "KEYWORDS", "ABSTRACT"}


def is_excluded_header(text: str) -> bool:
    """True if the header should be excluded from output (references/keywords/abstract)."""
    return normalize_header(text) in EXCLUDED_HEADERS


def content_list_to_text(data, normalize_math: bool = True) -> str:
    """Convert a MinerU *_content_list.json (a flat list of blocks) to body text.

    MinerU blocks carry a ``type`` (text/table/image/equation) and, for text
    blocks, a ``text_level`` (an int for headings, absent/None for body). This
    mirrors convert_dotsOcr_output.py's Section-header/Text handling: keep only
    text blocks, treat text_level blocks as headers, and drop everything under an
    excluded header (references/keywords/abstract) and all non-text blocks
    (tables, figures, equations).
    """
    # ordered list of [heading, [paragraphs]] (heading None = text before the
    # first header); never keyed by title, so repeated headings stay separate
    sections = [[None, []]]
    in_excluded_section = False

    for block in data:
        if block.get("type") != "text":
            # Skip tables, images, equations, etc.
            continue

        # one block = one paragraph = one output line (the scorers split on
        # newlines), so internal line breaks are collapsed
        text = " ".join((block.get("text") or "").split())
        if not text:
            continue

        if normalize_math:
            text = normalize_latex(text)

        if block.get("text_level"):  # truthy int -> heading
            if is_excluded_header(text):
                in_excluded_section = True
                continue
            clean_header = text.lstrip("# ").strip()
            in_excluded_section = False
            sections.append([clean_header, []])
        else:  # body paragraph
            if in_excluded_section:
                continue
            sections[-1][1].append(text)

    output_lines = []
    for head, paras in sections:
        if head is None:
            if not paras:
                continue
            output_lines.append("\n".join(paras))
        else:
            output_lines.append(f"## {head}")
            output_lines.append("\n".join(paras))
        output_lines.append("")

    return "\n".join(output_lines).strip()


def process_mineru_output(input_dir, output_dir, normalize_math: bool = True):
    """Walk a MinerU output tree and write one <doc>.txt per document.

    MinerU writes <input_dir>/<doc>/auto/<doc>_content_list.json, so we glob
    recursively rather than listing a flat directory.
    """
    os.makedirs(output_dir, exist_ok=True)
    json_files = sorted(
        glob.glob(os.path.join(input_dir, "**", "*_content_list.json"), recursive=True)
    )
    total_files = 0

    for json_path in json_files:
        filename = os.path.basename(json_path)
        # <doc>_content_list.json -> <doc>
        doc_name = filename[: -len("_content_list.json")]

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[ERROR] Reading {json_path}: {e}")
            continue

        full_text = content_list_to_text(data, normalize_math=normalize_math)

        output_path = os.path.join(output_dir, f"{doc_name}.txt")
        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        total_files += 1
        print(f"[OK] Saved: {output_path}")

    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured text from MinerU output "
        "(*_content_list.json), references/abstract/keywords removed."
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="MinerU output root (contains <doc>/auto/<doc>_content_list.json)",
    )
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    parser.add_argument(
        "--keep-latex",
        action="store_true",
        help="Keep inline LaTeX verbatim (default: normalize $...$ math to "
        "plain Unicode so it matches the plain-text ground truth).",
    )
    args = parser.parse_args()

    process_mineru_output(args.input, args.output, normalize_math=not args.keep_latex)


if __name__ == "__main__":
    main()
