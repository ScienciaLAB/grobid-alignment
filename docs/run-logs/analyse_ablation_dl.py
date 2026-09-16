"""Summarise the masking-vs-routing ablation: aggregates + paired contrasts."""

import json
import os
import sys
import numpy as np
from scipy import stats

SP = os.path.dirname(os.path.abspath(__file__))
RES = os.path.join(SP, "ablation_dl", "results")
REPO = "/data/workspace/lfoppiano/grobid/grobid-alignment-project/grobid-alignment"

ARMS = ["none", "paratext", "maskonly", "grouped"]
ARM_LABEL = {
    "none": "A  plain GROBID",
    "paratext": "P  + paratext masked",
    "maskonly": "B  + fig/tab masked (no routing)",
    "grouped": "C  + fig/tab routed  = GROBID+PP",
}
CONTRASTS = [
    ("none", "paratext", "paratext masking"),
    ("paratext", "maskonly", "fig/tab masking"),
    ("maskonly", "grouped", "routing"),
    ("none", "grouped", "full extension"),
]

LEX = [("normalized_similarity", "NS", +1), ("wer", "WER", -1)]
STR = [
    ("sec_f1", "Sec F1", +1),
    ("sec_order_tau", "Sec tau", +1),
    ("para_assign_acc", "P->S", +1),
    ("para_precision", "Para P", +1),
    ("para_recall", "Para R", +1),
]


def decontaminated_ids(tag):
    if tag != "LS":
        return None
    d = os.path.join(
        REPO,
        "data/fulltext-evaluation/202512_PMC_1943_lifescience/output/Grobid/raw-decontaminated",
    )
    return {
        f.replace(".grobid.tei.xml", "").replace(".tei.xml", "") for f in os.listdir(d)
    }


def load(tag, arm, kind):
    p = os.path.join(RES, f"{tag}_{arm}_{kind}.json")
    if not os.path.exists(p):
        return None
    return json.load(open(p))


def per_doc(tag, arm, kind, keep):
    d = load(tag, arm, kind)
    if d is None:
        return None
    out = {}
    for r in d["per_doc"]:
        f = r.get("file") or r.get("doc") or r.get("name")
        f = str(f).replace(".txt", "")
        if keep is not None and f not in keep:
            continue
        out[f] = r
    return out


def holm(pvals):
    order = np.argsort(pvals)
    adj = np.empty(len(pvals))
    running = 0.0
    m = len(pvals)
    for rank, i in enumerate(order):
        v = (m - rank) * pvals[i]
        running = max(running, v)
        adj[i] = min(1.0, running)
    return adj


def report(tag):
    keep = decontaminated_ids(tag)
    data = {}
    for arm in ARMS:
        lex = per_doc(tag, arm, "eval", keep)
        st = per_doc(tag, arm, "struct", keep)
        if lex is None or st is None:
            print(f"[{tag}] missing results for arm {arm}; skipping corpus")
            return
        data[arm] = (lex, st)

    ids = set(data[ARMS[0]][0])
    for arm in ARMS[1:]:
        ids &= set(data[arm][0])
    for arm in ARMS:
        ids &= set(data[arm][1])
    ids = sorted(ids)
    print(f"\n===== {tag}  (n = {len(ids)} documents, all four arms) =====\n")

    metrics = [(k, lbl, sign, 0) for k, lbl, sign in LEX] + [
        (k, lbl, sign, 1) for k, lbl, sign in STR
    ]

    hdr = f"{'arm':34s}" + "".join(f"{lbl:>9s}" for _, lbl, _, _ in metrics)
    print(hdr)
    print("-" * len(hdr))
    vec = {}
    for arm in ARMS:
        row = f"{ARM_LABEL[arm]:34s}"
        for k, lbl, sign, which in metrics:
            src = data[arm][which]
            v = np.array(
                [src[i].get(k) if src[i].get(k) is not None else np.nan for i in ids],
                float,
            )
            vec[(arm, k)] = v
            row += f"{np.nanmean(v):9.4f}"
        print(row)

    print(
        "\nPaired contrasts (Wilcoxon signed-rank, Holm-corrected within metric; d_z = Cohen's d_z)\n"
    )
    for k, lbl, sign, which in metrics:
        deltas, ps, dzs, ns = [], [], [], []
        for a, b, name in CONTRASTS:
            x, y = vec[(a, k)], vec[(b, k)]
            m = ~(np.isnan(x) | np.isnan(y))
            d = y[m] - x[m]
            deltas.append(d.mean())
            ns.append(m.sum())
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
        print(f"  {lbl} ({'higher better' if sign > 0 else 'lower better'})")
        for (a, b, name), d, p, dz, n in zip(CONTRASTS, deltas, adj, dzs, ns):
            star = "ns" if p >= 0.05 else ("*" if (d * sign) > 0 else "!")
            frac = float(np.mean((vec[(b, k)] - vec[(a, k)]) * sign > 1e-9))
            print(
                f"    {name:18s} {a:9s}->{b:9s}  d={d:+.4f}  d_z={dz:+.3f}  p={p:.2e} {star:2s}  n={n}  improved={frac:.1%}"
            )
        print()

    # figures
    print("  Figure recovery (caption-matched, threshold 0.70)")
    print(
        f"    {'arm':34s}{'P':>8s}{'R':>8s}{'F1':>8s}{'fidelity':>10s}{'TEI figs':>10s}"
    )
    for arm in ARMS:
        fc = load(tag, arm, "figcap")
        if fc is None or not fc.get("documents"):
            print(f"    {ARM_LABEL[arm]:34s}  (no figure eval)")
            continue
        e = fc["prf_emitted"]["0.70"]
        print(
            f"    {ARM_LABEL[arm]:34s}{e['precision']:8.3f}{e['recall']:8.3f}{e['f1']:8.3f}"
            f"{fc['by_kind']['all']['caption_fidelity_matched']:10.3f}{fc['tei_figures_all']:10d}"
        )
    print()


for tag in sys.argv[1:] or ["LS", "MS"]:
    report(tag)
