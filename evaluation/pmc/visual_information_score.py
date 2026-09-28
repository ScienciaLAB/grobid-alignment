"""Define a per-document "visual information" score from the raw PP-DocLayout
output and test which variant tracks the GROBID+PP gain.

Variants (all from the detector's raw boxes, no reference needed):
  area      sum of visual box area / (pages x page area)
  count     visual boxes per page
  pages     share of pages with at least one visual box
each for VISUAL = image, chart, table (+ their footer/seal variants) and for
VISUAL+formula. Page sizes from pdfinfo (points, same unit as the boxes at 72 dpi).
"""

import json
import os
import re
import subprocess
import sys
import numpy as np
from scipy import stats

R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOGS = os.path.join(R, "docs/run-logs/detector-size")
CORP = {
    "LS": ("202512_PMC_1943_lifescience", "PMC_1943_lifescience"),
    "MS": ("202603_PMC_2595_chem_phy", "PMC_2595_chem_phy"),
}
VISUAL = {"image", "chart", "table", "seal", "footer_image", "header_image"}
FORMULA = {"formula"}
DET = sys.argv[1] if len(sys.argv) > 1 else "M"  # raw-<DET> is the score source


def page_sizes(tag, pdf_dir):
    p = os.path.join(LOGS, f"pagesize_{tag}.tsv")
    if not os.path.exists(p):
        with open(p, "w") as out:
            for f in sorted(os.listdir(pdf_dir)):
                if not f.endswith(".pdf"):
                    continue
                info = subprocess.run(
                    ["pdfinfo", os.path.join(pdf_dir, f)],
                    capture_output=True,
                    text=True,
                ).stdout
                m = re.search(r"Page size:\s+([\d.]+) x ([\d.]+)", info)
                n = re.search(r"Pages:\s+(\d+)", info)
                out.write(
                    f"{f[:-4]}\t{n.group(1) if n else 0}\t{m.group(1) if m else 612}\t{m.group(2) if m else 792}\n"
                )
    return {
        line.split("\t")[0]: (
            int(line.split("\t")[1]),
            float(line.split("\t")[2]) * float(line.split("\t")[3]),
        )
        for line in open(p)
        if line.strip()
    }


def scores(raw_dir, sizes):
    out = {}
    for f in os.listdir(raw_dir):
        stem = f[:-5]
        if stem not in sizes:
            continue
        pages, parea = sizes[stem]
        boxes = json.load(open(os.path.join(raw_dir, f)))
        d = {}
        for name, cls in [("vis", VISUAL), ("visf", VISUAL | FORMULA)]:
            sel = [b for b in boxes if b["type"] in cls]
            d[f"area_{name}"] = sum(b["width"] * b["height"] for b in sel) / (
                max(pages, 1) * parea
            )
            d[f"count_{name}"] = len(sel) / max(pages, 1)
            d[f"pages_{name}"] = len({b["page"] for b in sel}) / max(pages, 1)
        out[stem] = d
    return out


def per_doc(p):
    return {r["file"].replace(".txt", ""): r for r in json.load(open(p))["per_doc"]}


def main():
    for tag, (cdir, sdir) in CORP.items():
        sizes = page_sizes(tag, f"{R}/data/sources/{sdir}/pdf")
        sc = scores(
            f"{R}/data/fulltext-evaluation/{cdir}/output/paddle/raw-{DET}", sizes
        )
        plain = per_doc(
            f"{R}/evaluation/pmc/results/projfix/ablation/{tag}_none_eval.json"
        )
        arms = {
            m: per_doc(
                f"{R}/evaluation/pmc/results/projfix/detector-size/{tag}_{m}_eval.json"
            )
            for m in "LMS"
        }
        ids = sorted(set(sc) & set(plain) & set(arms["L"]))
        gain = {
            m: np.array(
                [
                    arms[m][i]["normalized_similarity"]
                    - plain[i]["normalized_similarity"]
                    for i in ids
                ]
            )
            for m in "LMS"
        }
        print(f"\n===== {tag}  n={len(ids)}  score source: raw-{DET}")
        print(
            f"  {'variant':12s}{'median':>8s}{'rho vs dNS L':>14s}{'rho vs dNS M':>14s}{'rho vs dNS S':>14s}"
        )
        for k in [
            "area_vis",
            "area_visf",
            "count_vis",
            "count_visf",
            "pages_vis",
            "pages_visf",
        ]:
            v = np.array([sc[i][k] for i in ids])
            print(
                f"  {k:12s}{np.median(v):8.3f}"
                + "".join(
                    f"{stats.spearmanr(v, gain[m]).correlation:14.3f}" for m in "LMS"
                )
            )
        # recommended: area_vis, quartile bins
        v = np.array([sc[i]["area_vis"] for i in ids])
        q = np.quantile(v, [0.25, 0.5, 0.75])
        print(f"\n  area_vis quartiles: {q[0]:.3f} / {q[1]:.3f} / {q[2]:.3f}")
        print(
            f"  {'quartile':10s}{'n':>6s}{'range':>16s}{'plain NS':>10s}{'dNS L':>8s}{'dNS M':>8s}{'dNS S':>8s}{'d_z L':>7s}"
        )
        edges = [-1, *q, 9]
        for qi, (lo, hi) in enumerate(zip(edges[:-1], edges[1:]), 1):
            m = (v > lo) & (v <= hi)
            ns0 = np.mean(
                [plain[i]["normalized_similarity"] for i, k in zip(ids, m) if k]
            )
            print(
                f"  Q{qi:<9d}{m.sum():6d}{f'{max(lo, 0):.3f}-{min(hi, v.max()):.3f}':>16s}{ns0:10.4f}"
                + "".join(f"{gain[a][m].mean():+8.4f}" for a in "LMS")
                + f"{gain['L'][m].mean() / gain['L'][m].std(ddof=1):7.2f}"
            )


if __name__ == "__main__":
    main()
