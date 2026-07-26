import os
import json
import glob
import argparse

from grobid_alignment_utils.text_normalization import normalize_header

# Headers to exclude: metadata (keywords), abstract and references.
# Compared against normalize_header() output (uppercase, stripped of numbering).
EXCLUDED_HEADERS = {"REFERENCES", "KEYWORDS", "ABSTRACT"}


def is_excluded_header(text: str) -> bool:
    """True if the header should be excluded from output (references/keywords/abstract)."""
    return normalize_header(text) in EXCLUDED_HEADERS


def content_list_to_text(data) -> str:
    """Convert a MinerU *_content_list.json (a flat list of blocks) to body text.

    MinerU blocks carry a ``type`` (text/table/image/equation) and, for text
    blocks, a ``text_level`` (an int for headings, absent/None for body). This
    mirrors convert_dotsOcr_output.py's Section-header/Text handling: keep only
    text blocks, treat text_level blocks as headers, and drop everything under an
    excluded header (references/keywords/abstract) and all non-text blocks
    (tables, figures, equations).
    """
    sections = {}
    current_section = None
    in_excluded_section = False

    for block in data:
        if block.get("type") != "text":
            # Skip tables, images, equations, etc.
            continue

        text = (block.get("text") or "").strip()
        if not text:
            continue

        if block.get("text_level"):  # truthy int -> heading
            if is_excluded_header(text):
                in_excluded_section = True
                continue
            clean_header = text.lstrip("# ").strip()
            current_section = clean_header
            in_excluded_section = False
            sections.setdefault(current_section, [])
        else:  # body paragraph
            if in_excluded_section:
                continue
            sections.setdefault(current_section, []).append(text)

    output_lines = []
    for head, paras in sections.items():
        if head is None:
            output_lines.append("\n".join(paras))
        else:
            output_lines.append(f"## {head}")
            output_lines.append("\n".join(paras))
        output_lines.append("")

    return "\n".join(output_lines).strip()


def process_mineru_output(input_dir, output_dir):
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

        full_text = content_list_to_text(data)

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
    args = parser.parse_args()

    process_mineru_output(args.input, args.output)


if __name__ == "__main__":
    main()
