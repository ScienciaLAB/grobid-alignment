import json
import os
import argparse
from pathlib import Path


def convert_json(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    input_path = Path(input_dir)
    files = list(input_path.glob("*.json"))

    print(f"Processing {len(files)} files...")

    for json_file in files:
        try:
            with open(json_file, "r", encoding="utf-8") as f:
                data = json.load(f)

            for item in data:
                current_type = item.get("type", "").lower()

                targets = ["equation", "headnote", "footer"]

                if current_type in targets:
                    item["type"] = "paratext"

            # Save to output folder
            output_file = os.path.join(output_dir, json_file.name)
            with open(output_file, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=4)

        except Exception as e:
            print(f"Error on {json_file.name}: {e}")

    print("Done.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("input_dir", help="Folder with original JSONs")
    parser.add_argument(
        "--output", "-o", default="grobid_ready_json", help="Folder for modified JSONs"
    )
    args = parser.parse_args()

    convert_json(args.input_dir, args.output)
