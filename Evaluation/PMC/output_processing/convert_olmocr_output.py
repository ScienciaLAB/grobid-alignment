import os
import re
import argparse

REFERENCES_TITLES = {"references", "références"}
START_SECTIONS = {"abstract", "introduction"}


def clean_paragraph(text):
    text = re.sub(r"\[[0-9,\-\s]+\]", "", text)
    text = re.sub(r"[*_`]", "", text)
    return text.strip()


def is_section_heading(line):
    if not line:
        return False
    if line.lower() in REFERENCES_TITLES:
        return True
    if len(line.split()) > 15:
        return False
    return line[0].isupper() and not line.endswith(".") and not line.startswith("|")


# --- NEW: robust detection of Abstract/Introduction variants ---
def is_start_heading(line):
    text = line.strip()
    compact = re.sub(r"\s+", "", text).lower()

    # Direct matches ("abstract", "introduction", "intro")
    if compact in {"abstract", "introduction", "intro"}:
        return True

    # Numbered introduction forms: "1. Introduction", "1 Introduction"
    if re.match(r"^\d+\.?\s*(introduction|intro)\b[:\-\.]?$", text, flags=re.I):
        return True

    # Punctuation variations: "INTRODUCTION:", "INTRODUCTION -"
    if re.match(r"^(introduction|intro)\b[:\-\.]?$", text, flags=re.I):
        return True

    return False


def process_olmocr_md(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    for filename in os.listdir(input_dir):
        if not filename.endswith(".md"):
            continue

        path = os.path.join(input_dir, filename)
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        # --- UPDATED: use robust start detection ---
        has_start_section = any(is_start_heading(line) for line in lines)

        sections = {}
        raw_paragraphs = []
        current_section = None
        skip_until_start = has_start_section
        skip_mode = False
        in_html_table = False

        for line in lines:
            line = line.strip()
            if not line:
                continue

            # Skip OLMOCR noise
            if re.match(r"^\([a-z]\)", line.lower()):
                continue
            if re.search(r"\bpixel\b", line.lower()):
                continue
            if re.search(r"\bdeg\b", line.lower()):
                continue
            if line.startswith("!"):
                continue

            # HTML tables
            if "<table" in line.lower():
                in_html_table = True
                continue
            if "</table>" in line.lower():
                in_html_table = False
                continue
            if in_html_table:
                continue

            # Markdown tables
            if line.startswith("|") or line.startswith(":-") or line.startswith("---"):
                continue

            # References block
            if line.lower() in REFERENCES_TITLES:
                skip_mode = True
                continue
            if skip_mode:
                continue

            # --- UPDATED: skip until real INTRO/ABSTRACT detected ---
            if skip_until_start:
                if is_start_heading(line):
                    skip_until_start = False
                    current_section = line
                    sections.setdefault(current_section, [])
                continue

            # Section heading
            if is_section_heading(line):
                current_section = line
                sections.setdefault(current_section, [])
                continue

            clean = clean_paragraph(line)
            if not clean:
                continue

            # Append paragraph
            if current_section:
                sections[current_section].append(clean)
            else:
                raw_paragraphs.append(clean)

        # Build output
        out_lines = []

        if raw_paragraphs:
            out_lines.append("\n".join(raw_paragraphs))
            out_lines.append("\n")

        for head, paras in sections.items():
            out_lines.append(f"## {head}\n")
            out_lines.append("\n".join(paras))
            out_lines.append("\n")

        result = "\n".join(out_lines).strip()
        out_path = os.path.join(output_dir, filename.replace(".md", ".txt"))

        with open(out_path, "w", encoding="utf-8") as out:
            out.write(result)

        print(f"Processed → {out_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", "-i", required=True)
    parser.add_argument("--output", "-o", required=True)
    args = parser.parse_args()

    process_olmocr_md(args.input, args.output)


if __name__ == "__main__":
    main()
