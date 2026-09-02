"""Derive the component-ablation mask payloads from the deployed (grouped) masks.

The ablation of `docs/component-ablation.md` separates masking from routing by
changing only the typed-area payload sent to GROBID. All three variants are
deterministic functions of the deployed `masks-grouped` output, so they are
generated here rather than stored:

    none      empty payload -- plain GROBID through the identical request path
    paratext  paratext areas only; figure/table regions not sent at all
    maskonly  figure/table relabelled `ignore`: the same tokens are withheld
              from the fulltext CRF but routed to no model

`maskonly` is the arm that isolates routing: `ignore` and `figure`/`table`
withhold an identical token set, but only the latter reach the figure and
table models (see Document.filterLayoutTokensByTypedAreas).
"""

import argparse
import json
from pathlib import Path

ARMS = ("none", "paratext", "maskonly")
ROUTED = ("figure", "table")


def derive(areas, arm):
    if arm == "none":
        return []
    if arm == "paratext":
        return [a for a in areas if a["type"] not in ROUTED]
    return [dict(a, type="ignore") if a["type"] in ROUTED else a for a in areas]


def main():
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument(
        "grouped_dir",
        type=Path,
        help="the deployed masks-grouped directory for one corpus",
    )
    p.add_argument(
        "-o",
        "--output-root",
        type=Path,
        default=None,
        help="parent for masks-<arm> (default: alongside grouped_dir)",
    )
    p.add_argument("--arms", nargs="+", choices=ARMS, default=list(ARMS))
    args = p.parse_args()

    root = args.output_root or args.grouped_dir.parent
    sources = sorted(args.grouped_dir.glob("*.json"))
    if not sources:
        p.error(f"no JSON masks found in {args.grouped_dir}")

    for arm in args.arms:
        out = root / f"masks-{arm}"
        out.mkdir(parents=True, exist_ok=True)
        for src in sources:
            with src.open() as fh:
                areas = json.load(fh)
            with (out / src.name).open("w") as fh:
                json.dump(derive(areas, arm), fh)
        print(f"{arm:9s} {len(sources):5d} files -> {out}")


if __name__ == "__main__":
    main()
