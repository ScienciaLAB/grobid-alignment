import os
import json
import argparse


def process_grobid_json(input_dir, output_dir):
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
        loose_paragraphs = []  # ← paragraphs without a heading

        # ---- Extract abstract ----
        abstract_list = data.get("biblio", {}).get("abstract", [])
        if abstract_list:
            abstract_texts = [
                item.get("text", "").strip()
                for item in abstract_list
                if item.get("text", "").strip()
            ]
            if abstract_texts:
                sections["Abstract"] = abstract_texts

        # ---- Extract body text ----
        if "body_text" in data:
            for paragraph in data["body_text"]:
                text = paragraph.get("text", "").strip()
                head = paragraph.get("head_section", "").strip()

                if not text:
                    continue

                if head:
                    # Valid section → group under a heading
                    sections.setdefault(head, []).append(text)
                else:
                    # No heading → store as unstructured
                    loose_paragraphs.append(text)

        # ---- Build the output text ----
        output_lines = []

        # Write sections with headings
        for head, paras in sections.items():
            output_lines.append(f"## {head}\n")
            output_lines.append("\n".join(paras))
            output_lines.append("\n\n")

        # Write loose paragraphs without headings
        if loose_paragraphs:
            output_lines.append("\n".join(loose_paragraphs))
            output_lines.append("\n")

        full_text = "\n".join(output_lines).strip()

        output_path = os.path.join(output_dir, f"{os.path.splitext(filename)[0]}.txt")
        with open(output_path, "w", encoding="utf-8") as out:
            out.write(full_text)

        print(f"Saved structured text for '{filename}' → {output_path}")

    print(f"\n All files processed successfully. Total processed: {total_files}")


def main():
    parser = argparse.ArgumentParser(
        description="Convert GROBID JSON outputs to structured text grouped by section."
    )
    parser.add_argument(
        "--input",
        "-i",
        required=True,
        help="Path to directory containing GROBID JSON output files.",
    )
    parser.add_argument(
        "--output",
        "-o",
        required=True,
        help="Path to directory where structured text files will be saved.",
    )

    args = parser.parse_args()
    process_grobid_json(args.input, args.output)


if __name__ == "__main__":
    main()
