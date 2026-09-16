"""Merge per-shard evaluation outputs into one final results JSON.

Reconstructs the Evaluator state (rank entries + ground-truth count) from each
shard's results_<model>_final_<mode>.json and calls the repo's own
Evaluator.save(), so the merged output is computed by exactly the same code
path as a serial run. pr_noscore() uses only order-independent sums, so the
merge is exact.
"""

import argparse
import json
import os
import sys

BENCH = "/Volumes/ExtremePro/sciencialab/grobid-alignment-project/table-extraction-benchmark"
sys.path.insert(0, os.path.join(BENCH, "src"))
sys.path.append(os.path.join(BENCH, "detr"))

from evaluation.evaluator_opt import Evaluator, RankEntry  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--shard_results",
        nargs="+",
        required=True,
        help="per-shard results_*_final_*.json files",
    )
    ap.add_argument("--td_type", choices=["bbox", "token"], required=True)
    ap.add_argument("--model", default="grobid")
    ap.add_argument("--out", required=True, help="output final results JSON path")
    args = ap.parse_args()

    ev = Evaluator(token=args.td_type == "token", score=False, model_name=args.model)
    for path in args.shard_results:
        with open(path) as fh:
            d = json.load(fh)
        ev.ground_truths += d["ground_truths"]
        alld = d.get("all") or {}
        if not alld:
            continue
        ious, tops, cons, teds, idxp = (
            alld[k] for k in ("iou", "top", "con", "teds", "idx_pred")
        )
        names = alld["img_name"]
        # img_name was saved as a (1, n) transposed array
        if names and isinstance(names[0], list):
            names = names[0]
        assert len(ious) == len(names), f"length mismatch in {path}"
        for i in range(len(ious)):
            ev.rank.append(
                RankEntry(
                    score=None,
                    iou=float(ious[i]),
                    top=float(tops[i]),
                    con=float(cons[i]),
                    teds=float(teds[i]),
                    idx_pred=int(idxp[i]),
                    img_name=str(names[i]),
                )
            )
        print(f"{os.path.basename(path)}: {len(ious)} preds, gt+={d['ground_truths']}")

    ev.save(args.out)
    print(ev)


if __name__ == "__main__":
    main()
