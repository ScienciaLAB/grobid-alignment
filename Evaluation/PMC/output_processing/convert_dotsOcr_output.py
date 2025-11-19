import os
import json
import argparse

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
        current_section = "UNKNOWN"

        for block in data:
            category = block.get("category", "").strip()
            text = block.get("text", "").strip()

            if not text: 
                continue 

            if category == "Section-header":
                clean_title = text.lstrip("# ").strip()
                # Skip References section completely
                if clean_title.upper() in ["REFERENCES", "RÉFÉRENCES"]:
                    current_section = "SKIP_REFERENCES"
                    continue

                current_section = clean_title
                sections.setdefault(current_section, [])
                continue


            if category == "Text":
                if current_section == "SKIP_REFERENCES":
                    continue  # skip reference paragraphs entirely
                sections.setdefault(current_section, []).append(text)
                continue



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
        description="Extract section titles + paragraph text from DOTS-OCR JSON files."
    )
    parser.add_argument("--input", "-i", required=True, help="Input JSON directory")
    parser.add_argument("--output", "-o", required=True, help="Output TXT directory")
    args = parser.parse_args()

    process_dotsOcr_json(args.input, args.output)


if __name__ == "__main__":
    main()
