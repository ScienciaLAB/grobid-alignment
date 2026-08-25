#!/usr/bin/env python3
"""Paired significance test for the caption-based figure metric between two
GROBID configurations on the SAME documents.

Per document (restricted to docs with >=1 gold figure and present for both
systems) we compute two figure metrics from the Hungarian one-to-one matching in
figure_caption_evaluation:

  * caption_similarity : mean assigned similarity over the doc's gold figures
                         (unmatched gold count as 0.0)               [higher better]
  * caption_recall70   : fraction of the doc's gold figures matched >= 0.70
                                                                     [higher better]

The two systems are compared paired (same documents) with the project's own
paired_comparison (paired t-test + Wilcoxon signed-rank + Cohen's d_z), plus a
bootstrap 95% CI on the mean paired difference. This mirrors the methodology of
compute_statistical_significance.py.

Usage:
    python evaluation/pmc/figure_caption_significance.py \
        --jats <dir> \
        --a  <label>=<tei_dir>[:suffix] \
        --b  <label>=<tei_dir>[:suffix] \
        [--json OUT]
"""

import os
import sys
import argparse
import json
from statistics import mean
import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
import importlib.util
import glob as _glob
from figure_caption_evaluation import jats_figs, tei_figs, match  # type: ignore

# import paired_comparison from the sibling stats module (has a hyphen-free name)
_spec = importlib.util.spec_from_file_location(
    "css",
    os.path.join(os.path.dirname(__file__), "compute_statistical_significance.py"),
)
_css = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_css)
paired_comparison = _css.paired_comparison
ALPHA = _css.ALPHA


def per_doc_metrics(jats_dir, tei_dir, suffix):
    """{doc_id: {caption_similarity, caption_recall70}} over docs with >=1 gold fig."""
    out = {}
    files = sorted(
        _glob.glob(os.path.join(jats_dir, "*.nxml"))
        + _glob.glob(os.path.join(jats_dir, "*.xml"))
    )
    for jats in files:
        base = os.path.splitext(os.path.basename(jats))[0]
        tei = os.path.join(tei_dir, base + suffix)
        if not os.path.exists(tei):
            continue
        gold = jats_figs(jats)
        if not gold:
            continue
        td = tei_figs(tei)
        sims = [sim for _, sim in match([g[1] for g in gold], td)]
        out[base] = {
            "caption_similarity": mean(sims),
            "caption_recall70": sum(1 for s in sims if s >= 0.70) / len(sims),
        }
    return out


def bootstrap_ci_meandiff(diff, n_boot=10000, seed=12345):
    rng = np.random.default_rng(seed)
    d = np.asarray(diff, dtype=float)
    n = d.size
    if n < 2:
        return (0.0, 0.0)
    idx = rng.integers(0, n, size=(n_boot, n))
    boots = d[idx].mean(axis=1)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return (round(float(lo), 4), round(float(hi), 4))


def parse_sys(spec):
    label, rest = spec.split("=", 1)
    if ":" in rest:
        tei_dir, suffix = rest.rsplit(":", 1)
    else:
        tei_dir, suffix = rest, ".grobid.tei.xml"
    return label, tei_dir, suffix


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--jats", required=True)
    ap.add_argument("--a", required=True, help="label=tei_dir[:suffix] (baseline)")
    ap.add_argument("--b", required=True, help="label=tei_dir[:suffix]")
    ap.add_argument("--json", default=None)
    args = ap.parse_args()

    la, da, sa = parse_sys(args.a)
    lb, db, sb = parse_sys(args.b)
    A = per_doc_metrics(args.jats, da, sa)
    B = per_doc_metrics(args.jats, db, sb)
    common = sorted(set(A) & set(B))

    print(f"# Figure-caption significance: {la}  vs  {lb}")
    print(f"  jats            : {args.jats}")
    print(
        f"  docs (>=1 fig) A : {len(A)}   B : {len(B)}   paired common : {len(common)}"
    )
    print(
        f"  {'metric':20} {'mean ' + la:>16} {'mean ' + lb:>16} {'diff(A-B)':>10} "
        f"{'wilcoxon p':>12} {'cohen dz':>9} {'95% CI diff':>18}"
    )

    results = {
        "a": la,
        "b": lb,
        "jats": args.jats,
        "n_pairs": len(common),
        "metrics": {},
    }
    for metric in ("caption_similarity", "caption_recall70"):
        a_vals = [A[f][metric] for f in common]
        b_vals = [B[f][metric] for f in common]
        comp = paired_comparison(a_vals, b_vals)
        ci = bootstrap_ci_meandiff(np.asarray(a_vals) - np.asarray(b_vals))
        ma, mb = mean(a_vals), mean(b_vals)
        sig = "SIG" if comp["wilcoxon_pvalue"] < ALPHA else "ns"
        print(
            f"  {metric:20} {ma:16.4f} {mb:16.4f} {comp['mean_diff']:10.4f} "
            f"{comp['wilcoxon_pvalue']:12.2e} {comp['cohen_dz']:9.3f} "
            f"[{ci[0]:.4f}, {ci[1]:.4f}] {sig}"
        )
        results["metrics"][metric] = {
            **comp,
            f"mean_{la}": round(ma, 4),
            f"mean_{lb}": round(mb, 4),
            "ci95_mean_diff": ci,
            "significant_uncorrected": bool(comp["wilcoxon_pvalue"] < ALPHA),
        }

    if args.json:
        with open(args.json, "w") as fh:
            json.dump(results, fh, indent=2)
        print(f"  wrote {args.json}")


if __name__ == "__main__":
    main()
