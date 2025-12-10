import os
import json
import argparse


def extract_docling_sections(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    total_files = 0

    ABSTRACT_LABELS = {
        "ABSTRACT",
        "ABSTRACT.",
        "INTRODUCTION",
        "INTRO",
        "1. Introduction",
        "I NTRODUCTION",
        "1 Introduction",
    }

    for filename in os.listdir(input_dir):
        if not filename.endswith(".json"):
            continue

        json_path = os.path.join(input_dir, filename)
        total_files += 1

        try:
            with open(json_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
                data = raw["document"]["json_content"]
        except Exception as e:
            print(f"Error reading {filename}: {e}")
            continue

        body = data.get("body", {})

        # dereference
        def get_ref(obj):
            if "$ref" not in obj:
                return None
            ref = obj["$ref"]
            parts = ref.split("/")
            array_name = parts[1]
            index = int(parts[2])
            return data[array_name][index]

        # reading-order items
        ordered_items = []
        for child in body.get("children", []):
            item = get_ref(child)
            if item:
                ordered_items.append(item)

        # detect  ABSTRACT section
        abstract_start_index = None
        for i, item in enumerate(ordered_items):
            if item.get("label") == "section_header":
                txt = (item.get("orig") or "").strip().upper()
                if txt in ABSTRACT_LABELS:
                    abstract_start_index = i
                    break

        # If abstract exists ignore everything before it
        if abstract_start_index is not None:
            items = ordered_items[abstract_start_index:]
        else:
            items = ordered_items[:]

        sections = {}
        current_section = ""
        found_section_headers = False
        raw_no_section_paragraphs = []

        for item in items:
            label = item.get("label", "")
            text = (item.get("orig") or "").strip()

            if not text:
                continue

            # skip headers/footers
            if label in ["page_header", "page_footer"]:
                continue

            # SECTION HEADER
            if label == "section_header":
                found_section_headers = True
                clean = text.strip()

                # skip REFERENCES
                if clean.upper() in ["REFERENCES", "RÉFÉRENCES"]:
                    current_section = "SKIP_REFERENCES"
                    continue

                current_section = clean
                sections.setdefault(current_section, [])
                continue

            # NORMAL TEXT
            if label == "text":
                if current_section == "SKIP_REFERENCES":
                    continue

                if not found_section_headers:
                    raw_no_section_paragraphs.append(text)
                else:
                    sections.setdefault(current_section, []).append(text)
                continue

        if found_section_headers:
            output_lines = []
            for head, paras in sections.items():
                output_lines.append(f"## {head}\n")
                output_lines.append("\n".join(paras))
                output_lines.append("\n")
            full_text = "\n".join(output_lines).strip()
        else:
            full_text = "\n".join(raw_no_section_paragraphs).strip()

        output_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.txt")
        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        print(f"Saved structured text for '{filename}' → {output_path}")

    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract section titles and paragraph text from Docling JSON files with abstract trimming."
    )
    parser.add_argument("--input", "-i", required=True, help="Input JSON directory")
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    args = parser.parse_args()

    extract_docling_sections(args.input, args.output)


if __name__ == "__main__":
    main()
