#!/usr/bin/env python3
"""Figure-reintegration evaluation via captions: JATS gold <fig> vs GROBID TEI.

The PMC JATS reference has no PDF coordinates, so figure *localization* (IoU)
against the gold is not available. Instead we evaluate figure reintegration
through captions: each gold figure caption is matched one-to-one (Hungarian,
maximizing text similarity) to a TEI <figure>/<figDesc>, and we report two
distinct quantities so a low score is never ambiguous:

  * RECALL   -- fraction of gold figures whose assigned TEI figure clears a
                similarity threshold (was the figure recovered & caption-attached
                well enough to be recognizable).
  * FIDELITY -- mean similarity over the matched pairs only (how faithful the
                caption text is *when* a figure is paired). Isolates caption-text
                quality from recovery.

Precision is reported under two denominators, and the distinction matters:
`prf_emitted` charges every serialised non-table <figure> that matched no gold
figure as a false positive (captionless ones included) -- this is figure-set
precision in the usual sense. `prf_captioned` restricts the denominator to
caption-bearing figures, which conditions on a caption having been attached and
so measures caption-binding quality only. A system emitting many uncaptioned
detector boxes scores well on the latter and badly on the former; quoting only
the latter as "figure-extraction precision" overstates such a system.

Gold <fig> is split into Figure vs Scheme (JATS <label>). TEI <figure
type="table"> is excluded (tables are evaluated separately, GriTS). Similarity is
difflib.SequenceMatcher.ratio (Ratcliff-Obershelp) -- the same estimator as the
stdlib normalized_similarity used elsewhere in this evaluation.

Usage:
    python evaluation/pmc/figure_caption_evaluation.py \
        <jats_dir> <tei_dir> [--suffix .grobid.tei.xml] [--label NAME] [--json OUT]
"""

import os
import re
import sys
import glob
import html
import json
import argparse
from difflib import SequenceMatcher
from statistics import mean

# Make the in-repo grobid_alignment_utils importable when run as a file.
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from scipy.optimize import linear_sum_assignment
from grobid_alignment_utils.text_normalization import normalize_text_full

TAG_RE = re.compile(r"<[^>]+>")
PREFIX_RE = re.compile(
    r"^\s*(fig(ure)?s?|scheme|plate|chart)\.?\s*\d+\s*[.:)]?\s*", re.I
)
TH_RECALL = 0.70


def norm(s: str) -> str:
    s = normalize_text_full(html.unescape(TAG_RE.sub(" ", s)))
    return PREFIX_RE.sub("", s).strip()


def jats_figs(path):
    x = open(path, encoding="utf-8", errors="replace").read()
    figs = []
    for f in re.findall(r"<fig\b.*?</fig>", x, flags=re.S):
        lab = re.search(r"<label\b.*?</label>", f, flags=re.S)
        kind = (
            "scheme" if lab and re.search(r"scheme", lab.group(0), re.I) else "figure"
        )
        cap = re.search(r"<caption\b.*?</caption>", f, flags=re.S)
        c = norm(cap.group(0) if cap else f)
        if len(c) >= 10:
            figs.append((kind, c))
    return figs


def tei_fig_stats(path):
    """(caption_texts, n_all_nontable, n_captionless) for one TEI file.

    `caption_texts` holds only figures carrying a usable <figDesc> (>= 10 chars
    after normalisation) -- those are the only ones that can enter caption
    matching. `n_all_nontable` counts *every* serialised non-table <figure>,
    including captionless ones, and is the denominator of the emitted-figure
    precision (see `evaluate`)."""
    x = open(path, encoding="utf-8", errors="replace").read()
    caps = []
    n_all = 0
    for f in re.findall(r"<figure\b.*?</figure>", x, flags=re.S):
        if re.match(r'<figure\b[^>]*type="table"', f):
            continue
        n_all += 1
        d = re.search(r"<figDesc\b.*?</figDesc>", f, flags=re.S)
        if d:
            c = norm(d.group(0))
            if len(c) >= 10:
                caps.append(c)
    return caps, n_all, n_all - len(caps)


def tei_figs(path):
    """Caption-bearing figures only (back-compat wrapper used by the paired
    significance script, which scores recall-side metrics only)."""
    return tei_fig_stats(path)[0]


def match(gold_texts, tei_texts, greedy=False):
    """(gold_idx, sim) per gold caption; unmatched -> 0.0.

    Default: optimal one-to-one assignment (Hungarian). With greedy=True each
    gold caption independently takes its best TEI figDesc (a TEI figDesc may be
    reused across several gold captions)."""
    if not gold_texts:
        return []
    if not tei_texts:
        return [(i, 0.0) for i in range(len(gold_texts))]
    S = [[SequenceMatcher(None, g, t).ratio() for t in tei_texts] for g in gold_texts]
    if greedy:
        return [(i, max(row)) for i, row in enumerate(S)]
    rows, cols = linear_sum_assignment([[1 - s for s in r] for r in S])
    assigned = {r: c for r, c in zip(rows, cols)}
    return [
        (i, S[i][assigned[i]] if i in assigned else 0.0) for i in range(len(gold_texts))
    ]


def evaluate(jats_dir, tei_dir, suffix, greedy=False):
    agg = {
        k: dict(n_gold=0, m70=0, m90=0, sims=[], paired=[])
        for k in ("all", "figure", "scheme")
    }
    n_tei = n_tei_all = n_captionless = docs = 0
    files = sorted(
        glob.glob(os.path.join(jats_dir, "*.nxml"))
        + glob.glob(os.path.join(jats_dir, "*.xml"))
    )
    for jats in files:
        base = os.path.splitext(os.path.basename(jats))[0]
        tei = os.path.join(tei_dir, base + suffix)
        if not os.path.exists(tei):
            continue
        docs += 1
        gold = jats_figs(jats)
        td, td_all, td_none = tei_fig_stats(tei)
        n_tei += len(td)
        n_tei_all += td_all
        n_captionless += td_none
        for i, sim in match([g[1] for g in gold], td, greedy=greedy):
            for key in (gold[i][0], "all"):
                a = agg[key]
                a["n_gold"] += 1
                a["sims"].append(sim)
                if sim > 0:
                    a["paired"].append(sim)
                if sim >= 0.70:
                    a["m70"] += 1
                if sim >= 0.90:
                    a["m90"] += 1
    out = {
        "documents": docs,
        "tei_figures": n_tei,  # caption-bearing only (matchable)
        "tei_figures_all": n_tei_all,  # every serialised non-table <figure>
        "tei_figures_captionless": n_captionless,
        "by_kind": {},
    }
    for k, a in agg.items():
        if a["n_gold"]:
            out["by_kind"][k] = {
                "gold_figures": a["n_gold"],
                "recall@0.70": round(a["m70"] / a["n_gold"], 4),
                "recall@0.90": round(a["m90"] / a["n_gold"], 4),
                "caption_fidelity_matched": round(mean(a["paired"]), 4)
                if a["paired"]
                else 0.0,
                "mean_sim_all": round(mean(a["sims"]), 4) if a["sims"] else 0.0,
            }
    # Detection-style precision/recall/F1 on the combined figure set. A match
    # (one-to-one, similarity >= tau) is a TP; unmatched gold = FN. Reported
    # under TWO precision denominators, because they answer different questions
    # and only the first is "figure-extraction precision" in the usual sense:
    #
    #   prf_emitted   -- FP = every serialised non-table <figure> that is not a
    #                    TP, captionless ones included. This is the honest
    #                    figure-set precision: a detector box emitted as a
    #                    <figure> with no caption is a prediction that matched
    #                    no gold figure, so it must be charged as a FP.
    #   prf_captioned -- FP = caption-bearing figures only. This conditions on
    #                    a caption having been attached and therefore measures
    #                    "when a figure is emitted WITH a caption, is it the
    #                    right one" -- caption-binding quality, NOT extraction
    #                    precision. Reporting it alone hides captionless output
    #                    entirely (it is neither TP nor FP), which silently
    #                    rewards a system that emits many uncaptioned boxes.
    #
    # Recall is identical under both (the gold set is unchanged).
    allk = agg["all"]
    out["prf_emitted"] = {}
    out["prf_captioned"] = {}
    for tau, tp in (("0.70", allk["m70"]), ("0.90", allk["m90"])):
        rec = tp / allk["n_gold"] if allk["n_gold"] else 0.0
        for key, denom in (
            ("prf_emitted", n_tei_all),
            ("prf_captioned", n_tei),
        ):
            prec = tp / denom if denom else 0.0
            f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
            out[key][tau] = {
                "tp": tp,
                "fp": denom - tp,
                "fn": allk["n_gold"] - tp,
                "precision": round(prec, 4),
                "recall": round(rec, 4),
                "f1": round(f1, 4),
            }
    return out


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("jats_dir")
    ap.add_argument("tei_dir")
    ap.add_argument(
        "--suffix",
        default=".grobid.tei.xml",
        help="TEI filename suffix after the doc id",
    )
    ap.add_argument("--label", default=None)
    ap.add_argument("--json", default=None, help="write result JSON here")
    ap.add_argument(
        "--greedy",
        action="store_true",
        help="greedy best-match instead of Hungarian one-to-one",
    )
    args = ap.parse_args()

    res = evaluate(args.jats_dir, args.tei_dir, args.suffix, greedy=args.greedy)
    label = args.label or args.tei_dir
    print(f"# {label}")
    print(f"  documents matched            : {res['documents']}")
    print(
        f"  TEI <figure> (non-table)     : {res['tei_figures_all']} "
        f"({res['tei_figures_all'] / max(res['documents'], 1):.2f}/doc)"
    )
    print(
        f"    of which caption-bearing   : {res['tei_figures']}\n"
        f"    of which captionless       : {res['tei_figures_captionless']} "
        f"({100 * res['tei_figures_captionless'] / max(res['tei_figures_all'], 1):.1f}%)"
    )
    print(
        f"  {'kind':7} {'gold':>6} {'recall@.70':>11} {'recall@.90':>11} "
        f"{'fidelity(match)':>16} {'mean-sim(all)':>13}"
    )
    for k in ("all", "figure", "scheme"):
        r = res["by_kind"].get(k)
        if r:
            print(
                f"  {k:7} {r['gold_figures']:6d} {r['recall@0.70']:11.3f} "
                f"{r['recall@0.90']:11.3f} {r['caption_fidelity_matched']:16.3f} "
                f"{r['mean_sim_all']:13.3f}"
            )
    for key, title in (
        (
            "prf_emitted",
            "figure-extraction P/R/F1  [FP = ALL emitted non-table figures]",
        ),
        (
            "prf_captioned",
            "caption-binding P/R/F1    [FP = caption-bearing only; "
            "captionless output excluded -- not extraction precision]",
        ),
    ):
        print(f"  {title}")
        print(
            f"  {'tau':>5} {'TP':>6} {'FP':>6} {'FN':>6} "
            f"{'precision':>10} {'recall':>8} {'f1':>7}"
        )
        for tau in ("0.70", "0.90"):
            p = res[key][tau]
            print(
                f"  {tau:>5} {p['tp']:6d} {p['fp']:6d} {p['fn']:6d} "
                f"{p['precision']:10.3f} {p['recall']:8.3f} {p['f1']:7.3f}"
            )
    if args.json:
        with open(args.json, "w") as fh:
            json.dump({"label": label, **res}, fh, indent=2)
        print(f"  wrote {args.json}")


if __name__ == "__main__":
    main()
