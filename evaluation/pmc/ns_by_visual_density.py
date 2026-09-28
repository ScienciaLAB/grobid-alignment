"""NS gain of GROBID+PP over plain GROBID, broken down by visual density
(gold figures+tables per page from JATS; and detector mask area share)."""

import json
import os
import re
import numpy as np
from scipy import stats

R = "/data/workspace/lfoppiano/grobid/grobid-alignment-project/grobid-alignment"
PAGES = os.path.join(R, "docs/run-logs/detector-size")
CORP = {
    "LS": ("202512_PMC_1943_lifescience", "PMC_1943_lifescience"),
    "MS": ("202603_PMC_2595_chem_phy", "PMC_2595_chem_phy"),
}


def per_doc(p):
    return {r["file"].replace(".txt", ""): r for r in json.load(open(p))["per_doc"]}


def gold_counts(jats_dir):
    out = {}
    for f in os.listdir(jats_dir):
        if os.path.isdir(os.path.join(jats_dir, f)):
            continue
        s = open(os.path.join(jats_dir, f), errors="ignore").read()
        stem = re.sub(r"\.(nxml|xml)$", "", f)
        out[stem] = (
            len(re.findall(r"<fig[ >]", s)),
            len(re.findall(r"<table-wrap[ >]", s)),
        )
    return out


def mask_share(mask_dir, pages):
    out = {}
    for f in os.listdir(mask_dir):
        stem = f[:-5]
        a = sum(
            b["width"] * b["height"]
            for b in json.load(open(os.path.join(mask_dir, f)))
            if b["type"] in ("figure", "table")
        )
        out[stem] = a / (595 * 842 * max(pages.get(stem, 1), 1))
    return out


for tag, (cdir, sdir) in CORP.items():
    pages = {
        line.split("\t")[0]: int(line.split("\t")[1])
        for line in open(f"{PAGES}/pages_{tag}.tsv")
        if line.strip()
    }
    gold = gold_counts(f"{R}/data/sources/{sdir}/jats")
    share = mask_share(
        f"{R}/data/fulltext-evaluation/{cdir}/output/paddle/masks-grouped", pages
    )
    plain = per_doc(f"{R}/evaluation/pmc/results/projfix/ablation/{tag}_none_eval.json")
    arms = {
        m: per_doc(
            f"{R}/evaluation/pmc/results/projfix/detector-size/{tag}_{m}_eval.json"
        )
        for m in "LMS"
    }
    ids = sorted(set(plain) & set(arms["L"]) & set(gold) & set(pages))
    dens = np.array([(gold[i][0] + gold[i][1]) / pages[i] for i in ids])
    shr = np.array([share.get(i, 0) for i in ids])
    ns0 = np.array([plain[i]["normalized_similarity"] for i in ids])
    w0 = np.array([plain[i]["wer"] for i in ids])
    print(
        f"\n===== {tag}  n={len(ids)}  gold fig+tab/page: median {np.median(dens):.2f}, mean {dens.mean():.2f}; "
        f"Spearman(density, NS gain L) rho={stats.spearmanr(dens, [arms['L'][i]['normalized_similarity'] for i in ids] - ns0).correlation:+.3f}, "
        f"Spearman(mask share, NS gain L) rho={stats.spearmanr(shr, [arms['L'][i]['normalized_similarity'] for i in ids] - ns0).correlation:+.3f}"
    )
    for name, key in [
        ("gold figures+tables per page (JATS)", dens),
        ("detector L figure+table area share of page (reference-free)", shr),
    ]:
        edges = (
            [0, 0.25, 0.5, 1.0, 99]
            if name.startswith("gold")
            else [0, 0.05, 0.10, 0.20, 9]
        )
        print(f"\n  by {name}")
        print(
            f"  {'bin':16s}{'n':>6s}{'plain NS':>10s}{'L NS':>8s}{'dNS L':>8s}{'dNS M':>8s}{'dNS S':>8s}{'plain WER':>11s}{'dWER L':>8s}{'d_z L':>7s}"
        )
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (key >= lo) & (key < hi)
            if m.sum() == 0:
                continue
            sel = [i for i, k in zip(ids, m) if k]
            d = {
                a: np.array([arms[a][i]["normalized_similarity"] for i in sel]) - ns0[m]
                for a in "LMS"
            }
            dw = np.array([arms["L"][i]["wer"] for i in sel]) - w0[m]
            lbl = f"[{lo:g}, {hi:g})" if hi < 9 else f">= {lo:g}"
            print(
                f"  {lbl:16s}{m.sum():6d}{ns0[m].mean():10.4f}{(ns0[m] + d['L']).mean():8.4f}{d['L'].mean():+8.4f}{d['M'].mean():+8.4f}{d['S'].mean():+8.4f}"
                f"{w0[m].mean():11.4f}{dw.mean():+8.4f}{d['L'].mean() / d['L'].std(ddof=1):7.2f}"
            )
