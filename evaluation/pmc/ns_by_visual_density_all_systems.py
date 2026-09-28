"""NS and WER of every system by visual-information quartile.

Visual information = share of page area covered by image/chart/table boxes in
the raw PP-DocLayout-M output (see visual_information_score.py). Documents
common to all systems; Bioinformatics restricted to the 1,926 decontaminated
documents as in the paper.
"""

import json
import os
import sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from visual_information_score import R, CORP, page_sizes, scores

RES = os.path.join(R, "evaluation/pmc/results/projfix")
SYSTEMS = [
    ("GROBID", "grobid"),
    ("GROBID+PP", "grobid_pp"),
    ("Docling", "docling"),
    ("dots.ocr", "dotsOcr"),
    ("olmOCR", "olmocr"),
    ("MinerU", "mineru"),
]
PREFIX = {"LS": "pmc_oa_2000", "MS": "pmc_CS_2595"}


def per_doc(p):
    return {r["file"]: r for r in json.load(open(p))["per_doc"]}


for tag, (cdir, sdir) in CORP.items():
    sc = scores(
        f"{R}/data/fulltext-evaluation/{cdir}/output/paddle/raw-M",
        page_sizes(tag, f"{R}/data/sources/{sdir}/pdf"),
    )
    sysd = {n: per_doc(f"{RES}/{PREFIX[tag]}_{k}_eval.json") for n, k in SYSTEMS}
    ids = set(sc)
    for d in sysd.values():
        ids &= set(d)
    if tag == "LS":
        dec = f"{R}/data/fulltext-evaluation/{cdir}/output/Grobid/raw-decontaminated"
        ids &= {f.replace(".grobid.tei.xml", "") for f in os.listdir(dec)}
    ids = sorted(ids)
    v = np.array([sc[i]["area_vis"] for i in ids])
    q = np.quantile(v, [0.25, 0.5, 0.75])
    edges = [-1, *q, 9]
    print(
        f"\n===== {tag}  n={len(ids)} documents common to all systems; visual area quartiles {q[0]:.3f} / {q[1]:.3f} / {q[2]:.3f}"
    )
    for metric, lbl in [("normalized_similarity", "NS"), ("wer", "WER")]:
        print(f"\n  {lbl}")
        print(
            f"  {'quartile':10s}{'range':>14s}{'n':>6s}"
            + "".join(f"{n:>11s}" for n, _ in SYSTEMS)
        )
        for qi, (lo, hi) in enumerate(zip(edges[:-1], edges[1:]), 1):
            m = (v > lo) & (v <= hi)
            sel = [i for i, k in zip(ids, m) if k]
            row = f"  Q{qi:<9d}{f'{max(lo, 0):.2f}-{min(hi, v.max()):.2f}':>14s}{len(sel):6d}"
            for n, _ in SYSTEMS:
                row += f"{np.mean([sysd[n][i][metric] for i in sel]):11.4f}"
            print(row)
        row = f"  {'all':10s}{'':>14s}{len(ids):6d}"
        for n, _ in SYSTEMS:
            row += f"{np.mean([sysd[n][i][metric] for i in ids]):11.4f}"
        print(row)
    print(
        "\n  NS gain Q4 - Q1 per system: "
        + ", ".join(
            f"{n} {np.mean([sysd[n][i]['normalized_similarity'] for i, k in zip(ids, (v > edges[3])) if k]) - np.mean([sysd[n][i]['normalized_similarity'] for i, k in zip(ids, (v <= edges[1])) if k]):+.4f}"
            for n, _ in SYSTEMS
        )
    )
