import os
import json
import argparse

from grobid_alignment_utils.latex_normalization import normalize_latex
from grobid_alignment_utils.projection import (
    drop_bibliography,
    is_excluded_header,
    strip_markdown_emphasis,
    strip_front_matter_with_rule,
    write_rule_log,
)


def process_dotsOcr_json(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    total_files = 0
    rules = {}

    for filename in os.listdir(input_dir):
        if not filename.endswith(".json"):
            continue

        json_path = os.path.join(input_dir, filename)
        total_files += 1

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"[ERROR] Reading {filename}: {e}")
            continue

        # ordered list of [heading, [paragraphs]] (heading None = text before
        # the first header); never keyed by title, so repeated headings are
        # kept as separate sections in document order
        sections = [[None, []]]
        in_excluded_section = False

        for block in data:
            category = block.get("category", "").strip()
            # one block = one paragraph = one output line (the scorers split on
            # newlines), so internal line breaks are collapsed
            text = strip_markdown_emphasis(
                normalize_latex(" ".join((block.get("text") or "").split()))
            )

            if not text:
                continue

            # Skip non-body categories entirely
            if category not in ("Section-header", "Text"):
                continue

            if category == "Section-header":
                if is_excluded_header(text):
                    in_excluded_section = True
                    continue

                # Strip markdown heading markers (e.g. "# ", "## ", "### ")
                clean_header = text.lstrip("# ").strip()
                in_excluded_section = False
                sections.append([clean_header, []])
                continue

            if category == "Text":
                # Skip text belonging to an excluded section
                if in_excluded_section:
                    continue
                sections[-1][1].append(text)
                continue

        output_lines = []

        for head, paras in sections:
            if head is None:
                if not paras:
                    continue
                output_lines.append("\n".join(paras))
                output_lines.append("")
            else:
                output_lines.append(f"## {head}")
                output_lines.append("\n".join(paras))
                output_lines.append("")

        full_text, rules[os.path.splitext(filename)[0]] = strip_front_matter_with_rule(
            "\n".join(output_lines)
        )
        full_text = drop_bibliography(full_text)

        output_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.txt")

        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        print(f"[OK] Saved: {output_path}")

    write_rule_log(output_dir, rules)
    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract structured text from DOTS-OCR JSON files (references removed)."
    )
    parser.add_argument("--input", "-i", required=True, help="Input JSON directory")
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    args = parser.parse_args()

    process_dotsOcr_json(args.input, args.output)


if __name__ == "__main__":
    main()
