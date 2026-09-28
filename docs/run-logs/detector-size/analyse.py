"""Detector-size comparison: PP-DocLayout-L / M / S behind GROBID+PP.

Aggregates + paired contrasts (same GROBID build for the three rows), plus the
projfix plain-GROBID and deployed-L rows for reference, plus timing.
"""

import json
import os
import sys

import numpy as np
from scipy import stats

REPO = "/data/workspace/lfoppiano/grobid/grobid-alignment-project/grobid-alignment"
RES = os.path.join(REPO, "evaluation/pmc/results/projfix/detector-size")
ABL = os.path.join(REPO, "evaluation/pmc/results/projfix/ablation")
SP = os.path.dirname(os.path.abspath(__file__))

MODELS = ["L", "M", "S"]
CONTRASTS = [("L", "M", "L -> M"), ("L", "S", "L -> S"), ("M", "S", "M -> S")]
LEX = [("normalized_similarity", "NS", +1), ("f1", "F1", +1), ("wer", "WER", -1)]
STR = [
    ("sec_f1", "Sec F1", +1),
    ("sec_order_tau", "Sec tau", +1),
    ("para_assign_acc", "P->S", +1),
    ("para_precision", "Para P", +1),
    ("para_recall", "Para R", +1),
]


def load(path):
    return json.load(open(path)) if os.path.exists(path) else None


def per_doc(d):
    out = {}
    for r in d["per_doc"]:
        f = r.get("file") or r.get("doc") or r.get("name")
        out[str(f).replace(".txt", "")] = r
    return out


def holm(p):
    order = np.argsort(p)
    adj = np.empty(len(p))
    run = 0.0
    m = len(p)
    for rank, i in enumerate(order):
        run = max(run, (m - rank) * p[i])
        adj[i] = min(1.0, run)
    return adj


def timing():
    print("===== Timing (this box: Xeon E5-2650 v4, 12c/24t, no GPU) =====\n")
    for name, f in [
        ("detector", "detector_timing.tsv"),
        ("GROBID stage", "grobid_timing.tsv"),
    ]:
        p = os.path.join(SP, f)
        if os.path.exists(p):
            print(f"-- {name} --")
            print(open(p).read())
    print(
        "Reference (paper, same machine): PP-DocLayout-L detector 4.73 / 6.49 s/doc "
        "(0.41 s/page); GROBID-full+typedAreas 1.086 / 1.590 s/doc (LS / MS).\n"
    )


def report(tag):
    rows = {}
    for m in MODELS:
        e = load(os.path.join(RES, f"{tag}_{m}_eval.json"))
        s = load(os.path.join(RES, f"{tag}_{m}_struct.json"))
        if e is None or s is None:
            print(f"[{tag}] missing results for {m}")
            return
        rows[m] = (per_doc(e), per_doc(s))
    ref = {
        "plain GROBID (projfix)": (
            load(os.path.join(ABL, f"{tag}_none_eval.json")),
            load(os.path.join(ABL, f"{tag}_none_struct.json")),
        ),
        "GROBID+PP L (projfix, build 460a4d5)": (
            load(os.path.join(ABL, f"{tag}_grouped_eval.json")),
            load(os.path.join(ABL, f"{tag}_grouped_struct.json")),
        ),
    }
    ids = set(rows["L"][0])
    for m in MODELS:
        ids &= set(rows[m][0]) & set(rows[m][1])
    ids = sorted(ids)
    metrics = [(k, label, s, 0) for k, label, s in LEX] + [
        (k, label, s, 1) for k, label, s in STR
    ]
    print(f"\n===== {tag}  (n = {len(ids)} documents) =====\n")
    hdr = f"{'system':40s}" + "".join(f"{label:>9s}" for _, label, _, _ in metrics)
    print(hdr)
    print("-" * len(hdr))
    for name, (e, s) in ref.items():
        if e is None or s is None:
            continue
        row = f"{name:40s}"
        for k, label, sign, which in metrics:
            row += f"{(e if which == 0 else s)['aggregate'].get(k, float('nan')):9.4f}"
        print(row)
    vec = {}
    for m in MODELS:
        row = f"{'GROBID+PP ' + m + ' (this run)':40s}"
        for k, label, sign, which in metrics:
            src = rows[m][which]
            v = np.array(
                [src[i].get(k) if src[i].get(k) is not None else np.nan for i in ids],
                float,
            )
            vec[(m, k)] = v
            row += f"{np.nanmean(v):9.4f}"
        print(row)
    print(
        "\nPaired contrasts (Wilcoxon signed-rank, Holm within metric; d_z = Cohen's d_z)\n"
    )
    for k, label, sign, which in metrics:
        deltas, ps, dzs, ns = [], [], [], []
        for a, b, _ in CONTRASTS:
            x, y = vec[(a, k)], vec[(b, k)]
            mk = ~(np.isnan(x) | np.isnan(y))
            d = y[mk] - x[mk]
            deltas.append(d.mean())
            ns.append(int(mk.sum()))
            if np.allclose(d, 0):
                ps.append(1.0)
                dzs.append(0.0)
            else:
                try:
                    ps.append(stats.wilcoxon(d).pvalue)
                except ValueError:
                    ps.append(1.0)
                dzs.append(d.mean() / d.std(ddof=1) if d.std(ddof=1) > 0 else 0.0)
        adj = holm(np.array(ps))
        print(f"  {label} ({'higher better' if sign > 0 else 'lower better'})")
        for (a, b, name), d, p, dz, n in zip(CONTRASTS, deltas, adj, dzs, ns):
            star = "ns" if p >= 0.05 else ("better" if (d * sign) > 0 else "WORSE")
            print(f"    {name:8s} d={d:+.4f}  d_z={dz:+.3f}  p={p:.2e} {star:6s} n={n}")
        print()

    print("  Figures (caption-matched, threshold 0.70)")
    print(
        f"    {'system':40s}{'P':>8s}{'R':>8s}{'F1':>8s}{'fidelity':>10s}{'TEI figs':>10s}"
    )
    for name, path in [
        ("GROBID+PP L (projfix)", os.path.join(ABL, f"{tag}_grouped_figcap.json"))
    ] + [
        (f"GROBID+PP {m} (this run)", os.path.join(RES, f"{tag}_{m}_figcap.json"))
        for m in MODELS
    ]:
        fc = load(path)
        if fc is None or not fc.get("documents"):
            print(f"    {name:40s}  (missing)")
            continue
        e = fc["prf_emitted"]["0.70"]
        print(
            f"    {name:40s}{e['precision']:8.3f}{e['recall']:8.3f}{e['f1']:8.3f}"
            f"{fc['by_kind']['all']['caption_fidelity_matched']:10.3f}{fc['tei_figures_all']:10d}"
        )
    print("\n  Tables (JATS label/caption matched)")
    print(
        f"    {'system':40s}{'P':>8s}{'R':>8s}{'F1':>8s}{'gold':>8s}{'pred':>8s}{'matched':>9s}"
    )
    for m in MODELS:
        t = load(os.path.join(RES, f"{tag}_{m}_tables.json"))
        if t is None:
            print(f"    {'GROBID+PP ' + m:40s}  (missing)")
            continue
        a = t["aggregate"]
        print(
            f"    {'GROBID+PP ' + m + ' (this run)':40s}{a['table_precision']:8.3f}{a['table_recall']:8.3f}"
            f"{a['table_f1']:8.3f}{a['total_gt_tables']:8d}{a['total_pred_tables']:8d}{a['total_matched']:9d}"
        )
    print()


timing()
for tag in sys.argv[1:] or ["LS", "MS"]:
    report(tag)
