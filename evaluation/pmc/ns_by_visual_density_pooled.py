"""NS of every system, and the GROBID+PP gain per detector size, by visual
information bin -- with ONE set of cuts for both corpora.

Cuts are the quartiles of the pooled distribution of the visual-area score
(image/chart/table box area share from the raw PP-DocLayout-M output, see
visual_information_score.py), so the bins are the same percentages on both
corpora and balanced over the pooled set. Document counts are printed for
every bin. Bioinformatics restricted to the 1,926 decontaminated documents
for the all-systems table (as in the paper); the L/M/S table uses all 1,943.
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
    return {
        str(r.get("file")).replace(".txt", ""): r for r in json.load(open(p))["per_doc"]
    }


SC_SIZES = {
    tag: page_sizes(tag, f"{R}/data/sources/{sdir}/pdf")
    for tag, (cdir, sdir) in CORP.items()
}
SC = {
    tag: scores(
        f"{R}/data/fulltext-evaluation/{cdir}/output/paddle/raw-M", SC_SIZES[tag]
    )
    for tag, (cdir, sdir) in CORP.items()
}
pooled = np.concatenate([[d["area_vis"] for d in sc.values()] for sc in SC.values()])
SPLIT_TOP = "--split-top" in sys.argv  # split the top quarter at p90 and p95
CUTS = np.quantile(
    pooled, [0.25, 0.5, 0.75, 0.9, 0.95] if SPLIT_TOP else [0.25, 0.5, 0.75]
)
EDGES = [-1, *CUTS, 9]


BOUNDS = [
    pooled[pooled > c].min() * 100 for c in CUTS
]  # observed lower bound of each upper bin


def labels(v):
    """bin labels: the observed lower bound (pooled) of each bin in % of page area,
    identical on both corpora; the top bin is open-ended"""
    return (
        [f"0 – {BOUNDS[0]:.1f} %"]
        + [f"{a:.1f} – {b:.1f} %" for a, b in zip(BOUNDS[:-1], BOUNDS[1:])]
        + [f"> {BOUNDS[-1]:.1f} %"]
    )


def bins(v):
    return [(v > lo) & (v <= hi) for lo, hi in zip(EDGES[:-1], EDGES[1:])]


for tag, (cdir, sdir) in CORP.items():
    sc = SC[tag]
    # --- all systems, common documents (LS decontaminated)
    sysd = {n: per_doc(f"{RES}/{PREFIX[tag]}_{k}_eval.json") for n, k in SYSTEMS}
    ids = set(sc)
    for d in sysd.values():
        ids &= set(d)
    if tag == "LS":
        dec = f"{R}/data/fulltext-evaluation/{cdir}/output/Grobid/raw-decontaminated"
        ids &= {f.replace(".grobid.tei.xml", "") for f in os.listdir(dec)}
    ids = sorted(ids)
    v = np.array([sc[i]["area_vis"] for i in ids])
    print(f"\n===== {tag}: all systems, n={len(ids)} documents common to all systems")
    for metric, lbl in [("normalized_similarity", "NS"), ("wer", "WER")]:
        print(f"\n  {lbl}")
        print(
            f"  {'area share':16s}{'n':>6s}" + "".join(f"{n:>11s}" for n, _ in SYSTEMS)
        )
        for lab, m in zip(labels(v), bins(v)):
            sel = [i for i, k in zip(ids, m) if k]
            print(
                f"  {lab:16s}{len(sel):6d}"
                + "".join(
                    f"{np.mean([sysd[n][i][metric] for i in sel]):11.4f}"
                    for n, _ in SYSTEMS
                )
            )
        print(
            f"  {'all':16s}{len(ids):6d}"
            + "".join(
                f"{np.mean([sysd[n][i][metric] for i in ids]):11.4f}"
                for n, _ in SYSTEMS
            )
        )
    # --- GROBID+PP gain by detector size, all documents
    plain = per_doc(f"{RES}/ablation/{tag}_none_eval.json")
    arms = {m: per_doc(f"{RES}/detector-size/{tag}_{m}_eval.json") for m in "LMS"}
    ids = sorted(
        set(sc) & set(plain) & set(arms["L"]) & set(arms["M"]) & set(arms["S"])
    )
    v = np.array([sc[i]["area_vis"] for i in ids])
    ns0 = np.array([plain[i]["normalized_similarity"] for i in ids])
    print(f"\n===== {tag}: GROBID+PP gain over plain GROBID by detector, n={len(ids)}")
    print(
        f"  {'area share':16s}{'n':>6s}{'plain NS':>10s}{'dNS L':>8s}{'dNS M':>8s}{'dNS S':>8s}{'plain WER':>11s}{'dWER L':>8s}{'d_z L':>7s}{'impr. L':>9s}"
    )
    for lab, m in zip(labels(v), bins(v)):
        sel = [i for i, k in zip(ids, m) if k]
        d = {
            a: np.array([arms[a][i]["normalized_similarity"] for i in sel]) - ns0[m]
            for a in "LMS"
        }
        dw = np.array([arms["L"][i]["wer"] for i in sel]) - np.array(
            [plain[i]["wer"] for i in sel]
        )
        print(
            f"  {lab:16s}{len(sel):6d}{ns0[m].mean():10.4f}{d['L'].mean():+8.4f}{d['M'].mean():+8.4f}{d['S'].mean():+8.4f}"
            f"{np.mean([plain[i]['wer'] for i in sel]):11.4f}{dw.mean():+8.4f}{d['L'].mean() / d['L'].std(ddof=1):7.2f}{np.mean(d['L'] > 1e-9) * 100:8.0f}%"
        )
    if SPLIT_TOP:
        import re

        print(
            f"\n  {tag}: 12 most visually dense documents (detector area share, pages, gold figures / tables, NS plain -> L, JATS article type, title)"
        )
        for j in np.argsort(-v)[:12]:
            i = ids[j]
            jats = f"{R}/data/sources/{sdir}/jats/{i}.nxml"
            jats = jats if os.path.exists(jats) else jats[:-5] + ".xml"
            t = open(jats, errors="ignore").read() if os.path.exists(jats) else ""
            m = re.search(r"<article-title[^>]*>(.*?)</article-title>", t, re.S)
            title = re.sub(r"<[^>]+>", "", m.group(1)).strip() if m else "?"
            at = re.search(r'article-type="([^"]+)"', t)
            print(
                f"    {v[j] * 100:5.1f} %  p={SC_SIZES[tag][i][0]:3d}  fig={len(re.findall(r'<fig[ >]', t)):3d} tab={len(re.findall(r'<table-wrap[ >]', t)):2d}  "
                f"NS {ns0[j]:.3f} -> {arms['L'][i]['normalized_similarity']:.3f}  [{at.group(1) if at else '?'}] {title[:70]}"
            )
