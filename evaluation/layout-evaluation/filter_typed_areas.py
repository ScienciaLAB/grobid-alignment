"""
Restrict typed-area files to a set of types and pages.

The oracle-mask comparison only holds if both sides mask the same kinds of
material on the same pages. PubLayNet annotates figures and tables on a prefix
of each document's pages, so the detector's masks have to be cut down to that
same scope before the two runs can be compared; anything else measures the
difference in scope, not the difference in detection quality.

Usage:
  python evaluation/layout-evaluation/filter_typed_areas.py \
    --input  data/publaynet/experiment/masks/paddle-raw \
    --output data/publaynet/experiment/masks/paddle \
    --types figure,table \
    --page-list /path/to/publaynet_pages.json
"""

import argparse
import json
import os


def main():
    parser = argparse.ArgumentParser(
        description="Restrict typed areas to types and pages"
    )
    parser.add_argument("--input", required=True, help="Folder of typed-area JSONs")
    parser.add_argument("--output", required=True)
    parser.add_argument(
        "--types",
        default=None,
        help="Comma-separated typed-area types to keep, applied after --map "
        "(default: all)",
    )
    parser.add_argument(
        "--map",
        dest="type_map",
        default=None,
        help="Comma-separated src=dst renames, e.g. image=figure,chart=figure. "
        "Raw PP-DocLayout labels have to be renamed before GROBID sees them: it "
        "only accepts figure, table, paratext and ignore",
    )
    parser.add_argument(
        "--page-list",
        default=None,
        help="JSON mapping document -> list of page indices to keep",
    )
    parser.add_argument(
        "--page-offset",
        type=int,
        default=1,
        help="Added to the page-list indices to reach GROBID's 1-based pages",
    )
    args = parser.parse_args()

    keep_types = set(args.types.split(",")) if args.types else None
    type_map = {}
    if args.type_map:
        for pair in args.type_map.split(","):
            src, _, dst = pair.partition("=")
            type_map[src.strip()] = dst.strip()
    pages_by_doc = None
    if args.page_list:
        with open(args.page_list, "r", encoding="utf-8") as f:
            pages_by_doc = {
                doc: {p + args.page_offset for p in pages}
                for doc, pages in json.load(f).items()
            }

    os.makedirs(args.output, exist_ok=True)
    files = kept = dropped = 0
    for name in sorted(os.listdir(args.input)):
        if not name.endswith(".json"):
            continue
        doc = name[:-5]
        with open(os.path.join(args.input, name), "r", encoding="utf-8") as f:
            areas = json.load(f)
        pages = pages_by_doc.get(doc) if pages_by_doc is not None else None
        filtered = []
        for area in areas:
            area = {**area, "type": type_map.get(area["type"], area["type"])}
            if keep_types is not None and area["type"] not in keep_types:
                continue
            if pages is not None and area["page"] not in pages:
                continue
            filtered.append(area)
        with open(os.path.join(args.output, name), "w", encoding="utf-8") as f:
            json.dump(filtered, f, indent=2)
        files += 1
        kept += len(filtered)
        dropped += len(areas) - len(filtered)

    print(f"{files} files, {kept} areas kept, {dropped} dropped")


if __name__ == "__main__":
    main()
