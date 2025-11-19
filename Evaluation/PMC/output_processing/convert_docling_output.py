import os
import json
import argparse

def extract_docling_sections(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    total_files = 0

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

        # The core arrays
        texts = data.get("texts", [])
        groups = data.get("groups", [])
        body = data.get("body", {})

        # Build a dictionary to dereference "#/texts/10" → texts[10]
        def get_ref(obj):
            if "$ref" not in obj:
                return None
            ref = obj["$ref"]
            parts = ref.split("/")
            array_name = parts[1]
            index = int(parts[2])
            return data[array_name][index]

        # -------------------------------
        # Collect all items in reading order
        # -------------------------------
        ordered_items = []
        for child in body.get("children", []):
            item = get_ref(child)
            if item is None:
                continue
            ordered_items.append(item)

        # -------------------------------
        # Extract sections
        # -------------------------------
        sections = {}
        current_section = "UNKNOWN"

        for item in ordered_items:
            label = item.get("label", "")
            layer = item.get("content_layer", "")
            text = (item.get("text") or "").strip()

            if not text:
                continue

            # Ignore headers/footers completely
            if label in ["page_header", "page_footer"]:
                continue

            # SECTION TITLES
            if label == "section_header":
                clean_title = text.strip()

                # Stop collecting when we hit REFERENCES
                if clean_title.upper() in ["REFERENCES", "RÉFÉRENCES"]:
                    current_section = "SKIP_REFERENCES"
                    continue

                current_section = clean_title
                sections.setdefault(current_section, [])
                continue

            # NORMAL TEXT PARAGRAPHS
            if label == "text":
                if current_section == "SKIP_REFERENCES":
                    continue
                sections.setdefault(current_section, []).append(text)
                continue

            # ignore captions, footnotes, tables, lists, etc
            # we only want real running text
            continue

        # -------------------------------
        # Write output TXT
        # -------------------------------
        output_lines = []
        for head, paras in sections.items():
            output_lines.append(f"## {head}\n")
            output_lines.append("\n".join(paras))
            output_lines.append("\n")

        full_text = "\n".join(output_lines).strip()

        output_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.txt")
        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        print(f"Saved structured text for '{filename}' → {output_path}")

    print(f"\nAll files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Extract section titles and paragraph text from Docling JSON files."
    )
    parser.add_argument("--input", "-i", required=True, help="Input JSON directory")
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    args = parser.parse_args()

    extract_docling_sections(args.input, args.output)


if __name__ == "__main__":
    main()
