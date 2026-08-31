"""
Render the JSONs produced by `oracle_mask_analysis.py` as markdown tables.

Usage:
  python evaluation/layout-evaluation/oracle_mask_report.py \
    docs/layout-detection/oracle_mask_*.json > docs/layout-detection/oracle-mask.md
"""

import argparse
import json
import os


def fmt(value):
    return "—" if value is None else f"{value:.3f}"


def model_name(path):
    return os.path.basename(path).replace("oracle_mask_", "").replace(".json", "")


def summary_table(results, variant, group):
    rows = [
        "| Detector | mask coverage | mask precision | body damage |",
        "| :--- | :---: | :---: | :---: |",
    ]
    for path, data in results:
        block = data["variants"][variant].get(group)
        if not block:
            continue
        rows.append(
            f"| {model_name(path)} | {fmt(block['coverage'])} | "
            f"{fmt(block['precision'])} | {fmt(block['body_damage'])} |"
        )
    return "\n".join(rows)


def category_table(results, variant, group, field):
    categories = []
    for _, data in results:
        block = data["variants"][variant].get(group)
        if block:
            for name in block["per_category"]:
                if name not in categories:
                    categories.append(name)
    rows = [
        "| Detector | " + " | ".join(categories) + " |",
        "| :--- |" + " :---: |" * len(categories),
    ]
    for path, data in results:
        block = data["variants"][variant].get(group)
        if not block:
            continue
        cells = [fmt(block["per_category"].get(c, {}).get(field)) for c in categories]
        rows.append(f"| {model_name(path)} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def group_table(results, variant):
    groups = []
    for _, data in results:
        for g in data["variants"][variant]:
            if g not in groups:
                groups.append(g)
    groups = ["all"] + sorted(g for g in groups if g != "all")
    rows = [
        "| Detector | " + " | ".join(groups) + " |",
        "| :--- |" + " :---: |" * len(groups),
    ]
    for path, data in results:
        cells = []
        for g in groups:
            block = data["variants"][variant].get(g)
            cells.append(fmt(block["coverage"]) if block else "—")
        rows.append(f"| {model_name(path)} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def main():
    parser = argparse.ArgumentParser(
        description="Markdown report of oracle-mask results"
    )
    parser.add_argument("results", nargs="+", help="JSONs from oracle_mask_analysis.py")
    parser.add_argument("--variant", default="pipeline")
    args = parser.parse_args()

    results = []
    for path in args.results:
        with open(path, "r", encoding="utf-8") as f:
            results.append((path, json.load(f)))
    results.sort(key=lambda r: model_name(r[0]))

    print(f"### Overall ({args.variant} masks, all pages)\n")
    print(summary_table(results, args.variant, "all"))
    print(f"\n### Overall ({args.variant} masks, scientific articles)\n")
    print(summary_table(results, args.variant, "scientific_articles"))
    print("\n### Mask coverage by document category\n")
    print(group_table(results, args.variant))
    print("\n### Area coverage by category (all pages)\n")
    print(category_table(results, args.variant, "all", "area_coverage"))
    print("\n### Suppressed-box rate by category (all pages)\n")
    print(category_table(results, args.variant, "all", "suppressed_rate"))
    print("\n### Area coverage by category (scientific articles)\n")
    print(category_table(results, args.variant, "scientific_articles", "area_coverage"))


if __name__ == "__main__":
    main()
