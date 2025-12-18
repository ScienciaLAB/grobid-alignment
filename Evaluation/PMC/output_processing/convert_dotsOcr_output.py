import os
import json
import argparse
import re

START_SECTIONS = {
    "ABSTRACT",
    "ABSTRACT.",
    "INTRODUCTION",
    "INTRO",
    "1. INTRODUCTION",
    "1 INTRODUCTION",
    "I NTRODUCTION",
    "1 Introduction",
}


def normalize_header(text):
    return re.sub(r"\s+", " ", text.strip()).upper()


def process_dotsOcr_json(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    total_files = 0

    for filename in os.listdir(input_dir):
        if not filename.endswith(".json"):
            continue

        json_path = os.path.join(input_dir, filename)
        total_files += 1

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception as e:
            print(f"Error reading {filename}: {e}")
            continue

        sections = {}
        current_section = None
        skip_references = False
        extraction_started = False  # <-- NEW FLAG

        for block in data:
            category = block.get("category", "").strip()
            text = block.get("text", "").strip()
            if not text:
                continue

            # -------------------------------------------------------
            # SECTION HEADER LOGIC
            # -------------------------------------------------------
            if category == "Section-header":
                clean_title = text.lstrip("# ").strip()
                norm_title = normalize_header(clean_title)

                # Skip references completely
                if norm_title in ["REFERENCES", "RÉFÉRENCES"]:
                    skip_references = True
                    current_section = None
                    continue

                skip_references = False

                # ---------------------------------------------------
                # NEW: Start extraction only at specific section headers
                # ---------------------------------------------------
                if not extraction_started:
                    if norm_title in START_SECTIONS:
                        extraction_started = True
                    else:
                        continue  # skip everything before Abstract/Intro

                current_section = clean_title
                sections.setdefault(current_section, [])
                continue

            # -------------------------------------------------------
            # TEXT BLOCK LOGIC
            # -------------------------------------------------------
            if category == "Text":
                if skip_references:
                    continue

                # Skip text before Abstract/Intro
                if not extraction_started:
                    continue

                sections.setdefault(current_section, []).append(text)
                continue

        # -------------------------------------------------------
        # If no valid start (no Abstract/Intro found)
        # → fallback to normal extraction
        # -------------------------------------------------------
        if not extraction_started:
            # Re-run simple extraction identical to your previous code
            sections = {}
            current_section = None
            skip_references = False

            for block in data:
                category = block.get("category", "").strip()
                text = block.get("text", "").strip()
                if not text:
                    continue

                if category == "Section-header":
                    clean_title = text.lstrip("# ").strip()
                    norm_title = normalize_header(clean_title)

                    if norm_title in ["REFERENCES", "RÉFÉRENCES"]:
                        skip_references = True
                        current_section = None
                        continue

                    skip_references = False
                    current_section = clean_title
                    sections.setdefault(current_section, [])
                    continue

                if category == "Text":
                    if skip_references:
                        continue
                    sections.setdefault(current_section, []).append(text)

        # -------------------------------------------------------
        # BUILD OUTPUT
        # -------------------------------------------------------
        output_lines = []

        for head, paras in sections.items():
            if head is None:
                output_lines.append("\n".join(paras))
                output_lines.append("\n")
                continue

            output_lines.append(f"## {head}\n")
            output_lines.append("\n".join(paras))
            output_lines.append("\n")

        full_text = "\n".join(output_lines).strip()

        # -------------------------------------------------------
        # SAVE TXT
        # -------------------------------------------------------
        output_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.txt")
        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        print(f"Saved structured text for '{filename}' → {output_path}")

    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract section titles + paragraph text from DOTS-OCR JSON files."
    )
    parser.add_argument("--input", "-i", required=True, help="Input JSON directory")
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    args = parser.parse_args()

    process_dotsOcr_json(args.input, args.output)


if __name__ == "__main__":
    main()
