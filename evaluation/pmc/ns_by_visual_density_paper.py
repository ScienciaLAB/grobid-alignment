"""Results by visual density, on the paper's document sets and with its tests.

Paper version of `ns_by_visual_density_pooled.py --split-top` (appendix
"Results by Visual Density"). Differences from the exploratory script:

* Bioinformatics is restricted to the 1,926 decontaminated documents
  everywhere (the exploratory gain table used all 1,943);
* plain GROBID vs GROBID+PP gets, per bin, a Student-t 95% CI on the mean
  paired difference, Cohen's d_z and a paired Wilcoxon test, Holm-corrected
  across the six bins;
* the all-systems tables get the superscripts of the paper's body-text table (Table 1): within
  each bin, paired Wilcoxon over all 15 system pairs, Holm-corrected, read off
  for the five pairs that involve GROBID+PP;
* a trend test (Spearman) and a top-bin-versus-rest contrast (bootstrap CI);
* what the documents at the two ends of the scale are (JATS article type,
  length, gold figure and table counts);
* no detector-size columns: the paper evaluates the deployed PP-DocLayout-L.

Everything the analysis needs is cached per document under
`docs/run-logs/detector-size/`, so it runs from the repository alone:

    visual_scores_{LS,MS}.tsv  pages and the three candidate visual scores, from
                               the raw PP-DocLayout-M boxes
                               (data/fulltext-evaluation/<corpus>/output/paddle/raw-M)
    jats_meta_{LS,MS}.tsv      article type, gold <fig> / <table-wrap> counts and
                               title, from data/sources/<corpus>/jats

The bucket data is only needed to rebuild those caches. Bin cut points are the
25/50/75/90/95th percentiles of the pooled area share over all 4,538 PDFs of
the two corpora, the same bins as `docs/detector-size.md`.

Usage:
    python evaluation/pmc/ns_by_visual_density_paper.py                 # Markdown
    python evaluation/pmc/ns_by_visual_density_paper.py --latex DIR     # + table rows
    python evaluation/pmc/ns_by_visual_density_paper.py --json FILE     # + all numbers
"""

import html
import json
import os
import re
import sys
from itertools import combinations

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from compute_statistical_significance import holm_correction, paired_comparison
from visual_information_score import CORP, LOGS, R, page_sizes, scores

RES = os.path.join(R, "evaluation/pmc/results/projfix")
EXCLUDED = os.path.join(
    R, "evaluation/pmc/statistics/projfix/bioinformatics_excluded_17.json"
)
# (display name, key in the result file names); GROBID+PP first, as in Table 1
SYSTEMS = [
    ("GROBID+PP", "grobid_pp"),
    ("GROBID", "grobid"),
    ("Docling", "docling"),
    ("MinerU", "mineru"),
    ("olmOCR", "olmocr"),
    ("dots.ocr", "dotsOcr"),
]
PREFIX = {"LS": "pmc_oa_2000", "MS": "pmc_CS_2595"}
NAME = {"LS": "Bioinformatics", "MS": "Materials Science"}
METRICS = [("normalized_similarity", "NS", +1), ("wer", "WER", -1)]
SCORES = [
    ("area", "area share of image/chart/table boxes"),
    ("boxes", "image/chart/table boxes per page"),
    ("pages_with", "share of pages with such a box"),
]
PCTS = [0.25, 0.5, 0.75, 0.9, 0.95]
SPARSE = 0.01  # "no visual content": under 1% of page area
ALPHA = 0.05
SEED = 20261001


def per_doc(path):
    return {
        str(r.get("file")).replace(".txt", ""): r
        for r in json.load(open(path))["per_doc"]
    }


def read_tsv(path):
    rows = [line.rstrip("\n").split("\t") for line in open(path)]
    return [dict(zip(rows[0], r)) for r in rows[1:]]


def visual_scores(tag):
    """{doc: {pages, area, boxes, pages_with}}; cached in the repository."""
    cache = os.path.join(LOGS, f"visual_scores_{tag}.tsv")
    if not os.path.exists(cache):
        cdir, sdir = CORP[tag]
        sizes = page_sizes(tag, f"{R}/data/sources/{sdir}/pdf")
        sc = scores(f"{R}/data/fulltext-evaluation/{cdir}/output/paddle/raw-M", sizes)
        with open(cache, "w") as out:
            out.write("document\tpages\tarea\tboxes\tpages_with\n")
            for doc in sorted(sc):
                d = sc[doc]
                out.write(
                    f"{doc}\t{sizes[doc][0]}\t{d['area_vis']:.6f}\t"
                    f"{d['count_vis']:.6f}\t{d['pages_vis']:.6f}\n"
                )
    return {
        r["document"]: {
            "pages": int(r["pages"]),
            "area": float(r["area"]),
            "boxes": float(r["boxes"]),
            "pages_with": float(r["pages_with"]),
        }
        for r in read_tsv(cache)
    }


def jats_meta(tag):
    """{doc: {type, fig, tab, title}} from the JATS; cached in the repository."""
    cache = os.path.join(LOGS, f"jats_meta_{tag}.tsv")
    if not os.path.exists(cache):
        _, sdir = CORP[tag]
        jdir = f"{R}/data/sources/{sdir}/jats"
        with open(cache, "w") as out:
            out.write("document\tarticle_type\tfig\ttab\ttitle\n")
            for f in sorted(os.listdir(jdir)):
                path = os.path.join(jdir, f)
                if os.path.isdir(path):
                    continue
                t = open(path, errors="ignore").read()
                m = re.search(r"<article-title[^>]*>(.*?)</article-title>", t, re.S)
                title = re.sub(r"<[^>]+>", "", m.group(1)) if m else "?"
                title = re.sub(r"\s+", " ", html.unescape(title)).strip()
                at = re.search(r'article-type="([^"]+)"', t)
                out.write(
                    f"{re.sub(r'[.]n?xml$', '', f)}\t{at.group(1) if at else '?'}\t"
                    f"{len(re.findall(r'<fig[ >]', t))}\t"
                    f"{len(re.findall(r'<table-wrap[ >]', t))}\t{title}\n"
                )
    return {
        r["document"]: {
            "type": r["article_type"],
            "fig": int(r["fig"]),
            "tab": int(r["tab"]),
            "title": r["title"],
        }
        for r in read_tsv(cache)
    }


VIS = {tag: visual_scores(tag) for tag in CORP}
META = {tag: jats_meta(tag) for tag in CORP}
POOLED = np.array([d["area"] for vs in VIS.values() for d in vs.values()])
CUTS = np.quantile(POOLED, PCTS)
EDGES = [-1.0, *CUTS, 9.0]
# a bin is labelled by its observed lower bound in the pooled set, in % of page area
BOUNDS = [POOLED[POOLED > c].min() * 100 for c in CUTS]
LABELS = (
    [f"0 – {BOUNDS[0]:.1f}"]
    + [f"{a:.1f} – {b:.1f}" for a, b in zip(BOUNDS[:-1], BOUNDS[1:])]
    + [f"> {BOUNDS[-1]:.1f}"]
)


def masks(v):
    return [(v > lo) & (v <= hi) for lo, hi in zip(EDGES[:-1], EDGES[1:])]


def tci(d):
    """mean and half-width of the Student-t 95% CI of the mean"""
    d = np.asarray(d, float)
    half = stats.t.ppf(1 - ALPHA / 2, len(d) - 1) * d.std(ddof=1) / np.sqrt(len(d))
    return float(d.mean()), float(half)


def evaluated(tag):
    ids = set(VIS[tag])
    if tag == "LS":
        ids -= set(json.load(open(EXCLUDED)))
    return ids


def paired_sets(tag):
    plain = per_doc(f"{RES}/{PREFIX[tag]}_grobid_eval.json")
    pp = per_doc(f"{RES}/{PREFIX[tag]}_grobid_pp_eval.json")
    ids = sorted(evaluated(tag) & set(plain) & set(pp))
    return plain, pp, ids


def contrast(a, p0, sign):
    """GROBID+PP (a) against plain (p0) on one metric."""
    comp = paired_comparison(a, p0)
    mean, half = tci(a - p0)
    return {
        "plain": float(p0.mean()),
        "pp": float(a.mean()),
        "delta": mean,
        "ci": half,
        "median_delta": float(np.median(a - p0)),
        "dz": comp["cohen_dz"] * sign,
        "improved": float(np.mean((a - p0) * sign > 1e-9)),
        "worse": float(np.mean((a - p0) * sign < -1e-9)),
        "p": comp["wilcoxon_pvalue"],
    }


def gain_table(tag):
    """plain GROBID vs GROBID+PP per bin, paired, on the evaluated documents."""
    plain, pp, ids = paired_sets(tag)
    v = np.array([VIS[tag][i]["area"] for i in ids])
    rows = []
    for b, m in enumerate(masks(v)):
        sel = [i for i, k in zip(ids, m) if k]
        row = {"bin": LABELS[b], "n": len(sel)}
        for metric, lbl, sign in METRICS:
            row[lbl] = contrast(
                np.array([pp[i][metric] for i in sel]),
                np.array([plain[i][metric] for i in sel]),
                sign,
            )
        rows.append(row)
    for _, lbl, _ in METRICS:
        adj = holm_correction([(b, r[lbl]["p"]) for b, r in enumerate(rows)])
        for b, r in enumerate(rows):
            r[lbl]["p_holm"] = adj[b]
    total = {"bin": "all", "n": len(ids)}
    trend = {}
    top = masks(v)[-1]
    for metric, lbl, sign in METRICS:
        a = np.array([pp[i][metric] for i in ids])
        p0 = np.array([plain[i][metric] for i in ids])
        total[lbl] = contrast(a, p0, sign)
        total[lbl]["p_holm"] = total[lbl]["p"]
        d = a - p0
        rho = stats.spearmanr(v, d)
        rng = np.random.default_rng(SEED)
        boot = [
            rng.choice(d[top], top.sum()).mean()
            - rng.choice(d[~top], (~top).sum()).mean()
            for _ in range(10000)
        ]
        trend[lbl] = {
            "spearman_rho": float(rho.correlation),
            "spearman_p": float(rho.pvalue),
            "top_minus_rest": float(d[top].mean() - d[~top].mean()),
            "top_minus_rest_ci": [
                float(np.percentile(boot, 2.5)),
                float(np.percentile(boot, 97.5)),
            ],
            "mannwhitney_p": float(stats.mannwhitneyu(d[top], d[~top]).pvalue),
        }
    return rows, total, trend


def score_comparison(tag):
    """Spearman of each candidate visual score with the per-document NS gain."""
    plain, pp, ids = paired_sets(tag)
    d = np.array(
        [
            pp[i]["normalized_similarity"] - plain[i]["normalized_similarity"]
            for i in ids
        ]
    )
    out = {}
    for key, _ in SCORES:
        rho = stats.spearmanr([VIS[tag][i][key] for i in ids], d)
        out[key] = (float(rho.correlation), float(rho.pvalue))
    return out


def systems_table(tag):
    """every system per bin, as in the paper's body-text table (Table 1): means over each system's
    own documents, paired Wilcoxon on the documents both systems of a pair
    processed, Holm-corrected over the 15 pairs inside each bin."""
    sysd = {n: per_doc(f"{RES}/{PREFIX[tag]}_{k}_eval.json") for n, k in SYSTEMS}
    ids = sorted(evaluated(tag))
    v = np.array([VIS[tag][i]["area"] for i in ids])
    out = {"n": len(ids), "rows": {lbl: [] for _, lbl, _ in METRICS}}
    groups = [(LABELS[b], m) for b, m in enumerate(masks(v))]
    groups.append(("all", np.ones(len(ids), bool)))
    names = [n for n, _ in SYSTEMS]
    for label, m in groups:
        sel = [i for i, k in zip(ids, m) if k]
        for metric, lbl, sign in METRICS:
            vals = {
                n: np.array([sysd[n][i][metric] for i in sel if i in sysd[n]])
                for n in names
            }
            comps = {}
            for a, b in combinations(names, 2):
                both = [i for i in sel if i in sysd[a] and i in sysd[b]]
                comps[(a, b)] = paired_comparison(
                    [sysd[a][i][metric] for i in both],
                    [sysd[b][i][metric] for i in both],
                )
            adj = holm_correction(
                [(key, comp["wilcoxon_pvalue"]) for key, comp in comps.items()]
            )
            means = {n: float(vals[n].mean()) for n in names}
            row = {
                "bin": label,
                "n": len(sel),
                "n_system": {n: int(len(vals[n])) for n in names},
                "mean": means,
                "median": {n: float(np.median(vals[n])) for n in names},
                "best": (max if sign > 0 else min)(means, key=means.get),
                "mark": {},
                "p_holm": {},
                "dz_vs_pp": {},
            }
            if lbl == "WER":
                row["wer_above_0_5"] = {n: int((vals[n] > 0.5).sum()) for n in names}
            for (a, b), comp in comps.items():
                if "GROBID+PP" not in (a, b):
                    continue
                other = b if a == "GROBID+PP" else a
                flip = 1 if a == "GROBID+PP" else -1
                diff = means["GROBID+PP"] - means[other]
                row["p_holm"][other] = adj[(a, b)]
                row["dz_vs_pp"][other] = comp["cohen_dz"] * flip * sign
                if adj[(a, b)] >= ALPHA:
                    row["mark"][other] = "ns"
                else:
                    row["mark"][other] = "*" if diff * sign > 0 else "‡"
            out["rows"][lbl].append(row)
    return out


def type_counts(tag, docs):
    types = {}
    for i in docs:
        types[META[tag][i]["type"]] = types.get(META[tag][i]["type"], 0) + 1
    return dict(sorted(types.items(), key=lambda kv: -kv[1]))


def ends_of_scale(tag, k=12):
    """what the sparsest and the densest documents are."""
    plain, pp, ids = paired_sets(tag)
    v = np.array([VIS[tag][i]["area"] for i in ids])
    pages = np.array([VIS[tag][i]["pages"] for i in ids])
    ns0 = np.array([plain[i]["normalized_similarity"] for i in ids])
    d = np.array([pp[i]["normalized_similarity"] for i in ids]) - ns0
    low_bin = masks(v)[0]
    sparse = v < SPARSE
    top = masks(v)[-1]

    def describe(m):
        sel = [i for i, k_ in zip(ids, m) if k_]
        return {
            "n": int(m.sum()),
            "median_pages": float(np.median(pages[m])),
            "p10_p90_pages": [float(x) for x in np.percentile(pages[m], [10, 90])],
            "plain_ns_mean": float(ns0[m].mean()),
            "plain_ns_median": float(np.median(ns0[m])),
            "plain_ns_zero": int((ns0[m] == 0).sum()),
            "plain_ns_below_0_8": int((ns0[m] < 0.8).sum()),
            "delta_ns_mean": float(d[m].mean()),
            "improved": float(np.mean(d[m] > 1e-9)),
            "types": type_counts(tag, sel),
            "no_gold_fig_tab": sum(
                1 for i in sel if META[tag][i]["fig"] + META[tag][i]["tab"] == 0
            ),
            "median_gold_objects": float(
                np.median([META[tag][i]["fig"] + META[tag][i]["tab"] for i in sel])
            ),
        }

    rows = []
    for j in np.argsort(-v)[:k]:
        i = ids[j]
        rows.append(
            {
                "doc": i,
                "share": float(v[j]),
                "pages": int(pages[j]),
                **META[tag][i],
                "ns_plain": float(ns0[j]),
                "ns_pp": float(ns0[j] + d[j]),
            }
        )
    return {
        "corpus": describe(np.ones(len(ids), bool)),
        "not_sparse": describe(~sparse),
        "lowest_bin": describe(low_bin),
        "sparse": describe(sparse),
        "lowest_bin_not_sparse": describe(low_bin & ~sparse),
        "top_bin": describe(top),
        "densest": rows,
    }


def fmt_p(p):
    return "<1e-10" if p < 1e-10 else f"{p:.1e}" if p < 1e-3 else f"{p:.3f}"


def fmt_types(types):
    return ", ".join(f"{k} {v}" for k, v in types.items())


def markdown(results):
    out = []
    out.append("# Results by visual density (paper version)\n")
    out.append(
        "Generated by `evaluation/pmc/ns_by_visual_density_paper.py`; "
        "do not edit by hand.\n"
    )
    out.append(
        "Visual density = share of the document's page area covered by the image, "
        "chart and table boxes of the raw PP-DocLayout-M output. Bins: pooled "
        f"25/50/75/90/95th percentiles over all {len(POOLED):,} PDFs; a bin is "
        f"labelled by its lower bound (% of page area): {', '.join(LABELS)}. "
        "Bioinformatics (LS) on the 1,926 decontaminated documents, Materials "
        "Science (MS) on 2,595.\n"
    )
    out.append("## Which visual score tracks the gain\n")
    out.append(
        "Spearman correlation with the per-document NS gain of GROBID+PP over "
        "plain GROBID:\n"
    )
    out.append("| score | LS ρ | LS p | MS ρ | MS p |")
    out.append("|---|---|---|---|---|")
    for key, label in SCORES:
        ls, ms = results["LS"]["scores"][key], results["MS"]["scores"][key]
        out.append(
            f"| {label} | {ls[0]:+.3f} | {fmt_p(ls[1])} | {ms[0]:+.3f} | {fmt_p(ms[1])} |"
        )
    out.append("")
    for tag in CORP:
        rows, total, trend = results[tag]["gain"]
        out.append(f"## {NAME[tag]} ({tag})\n")
        out.append(f"### GROBID+PP vs plain GROBID, n = {total['n']:,}\n")
        out.append(
            "| area share (%) | n | NS plain | NS +PP | ΔNS | 95% CI | median ΔNS | d_z | "
            "p (Holm) | improved / worse | WER plain | WER +PP | ΔWER | 95% CI | d_z | "
            "p (Holm) |"
        )
        out.append("|" + "---|" * 16)
        for r in rows + [total]:
            n, w = r["NS"], r["WER"]
            out.append(
                f"| {r['bin']} | {r['n']} | {n['plain']:.4f} | {n['pp']:.4f} | "
                f"{n['delta']:+.4f} | ±{n['ci']:.4f} | {n['median_delta']:+.4f} | "
                f"{n['dz']:.2f} | {fmt_p(n['p_holm'])} | "
                f"{n['improved'] * 100:.0f}% / {n['worse'] * 100:.0f}% | "
                f"{w['plain']:.4f} | {w['pp']:.4f} | {w['delta']:+.4f} | "
                f"±{w['ci']:.4f} | {w['dz']:.2f} | {fmt_p(w['p_holm'])} |"
            )
        out.append("")
        for lbl in ("NS", "WER"):
            t = trend[lbl]
            out.append(
                f"- Δ{lbl}: Spearman ρ(area share, Δ) = {t['spearman_rho']:+.3f} "
                f"(p = {fmt_p(t['spearman_p'])}); top bin minus all other documents "
                f"{t['top_minus_rest']:+.4f}, bootstrap 95% CI "
                f"[{t['top_minus_rest_ci'][0]:+.4f}, {t['top_minus_rest_ci'][1]:+.4f}], "
                f"Mann-Whitney p = {fmt_p(t['mannwhitney_p'])}."
            )
        out.append("")
        st = results[tag]["systems"]
        out.append(f"### All systems, n = {st['n']:,}\n")
        out.append(
            "As in the paper's body-text table (Table 1): means over each system's own documents, and "
            "marks comparing each system to GROBID+PP inside the bin (paired Wilcoxon "
            "on the documents both processed, Holm-corrected over the 15 system "
            "pairs): `*` GROBID+PP better, `‡` the other system better, `ns` not "
            "significant. Best mean per row in bold. The `all` row reproduces Table 1.\n"
        )
        for lbl in ("NS", "WER"):
            out.append(f"{lbl}:\n")
            out.append(
                "| area share (%) | n | " + " | ".join(n for n, _ in SYSTEMS) + " |"
            )
            out.append("|---|---|" + "---|" * len(SYSTEMS))
            for r in st["rows"][lbl]:
                cells = []
                for n, _ in SYSTEMS:
                    c = f"{r['mean'][n]:.4f}"
                    c = f"**{c}**" if n == r["best"] else c
                    if n != "GROBID+PP":
                        c += f" {r['mark'][n]}"
                    cells.append(c)
                out.append(f"| {r['bin']} | {r['n']} | " + " | ".join(cells) + " |")
            out.append("")
            for r in st["rows"][lbl][-3:-1]:
                med = ", ".join(f"{n} {r['median'][n]:.4f}" for n, _ in SYSTEMS)
                out.append(f"- medians, {r['bin']} %: {med}")
                if lbl == "WER":
                    tail = ", ".join(f"{n} {r['wer_above_0_5'][n]}" for n, _ in SYSTEMS)
                    out.append(f"  - documents with WER above 0.5: {tail}")
            out.append("")
        e = results[tag]["ends"]
        out.append("### The two ends of the scale\n")
        out.append(
            "| group | n | median pages (p10 – p90) | plain NS mean / median | "
            "plain NS = 0 | ΔNS | improved | median gold fig+tab | no gold fig/tab | "
            "JATS article types |"
        )
        out.append("|" + "---|" * 10)
        for key, label in [
            ("corpus", "all evaluated documents"),
            ("not_sparse", f"… without those under {SPARSE * 100:.0f} % visual area"),
            ("lowest_bin", f"lowest bin ({LABELS[0]} %)"),
            ("sparse", f"… of which under {SPARSE * 100:.0f} % visual area"),
            ("lowest_bin_not_sparse", "… the rest of the lowest bin"),
            ("top_bin", f"top bin ({LABELS[-1]} %)"),
        ]:
            g = e[key]
            out.append(
                f"| {label} | {g['n']} | {g['median_pages']:.0f} "
                f"({g['p10_p90_pages'][0]:.0f} – {g['p10_p90_pages'][1]:.0f}) | "
                f"{g['plain_ns_mean']:.4f} / {g['plain_ns_median']:.4f} | "
                f"{g['plain_ns_zero']} | {g['delta_ns_mean']:+.4f} | "
                f"{g['improved'] * 100:.0f}% | {g['median_gold_objects']:.0f} | "
                f"{g['no_gold_fig_tab']} | {fmt_types(g['types'])} |"
            )
        out.append("")
        out.append("The densest documents:\n")
        out.append(
            "| area share | pages | gold fig | gold tab | NS plain → +PP | type | title |"
        )
        out.append("|---|---|---|---|---|---|---|")
        for r in e["densest"]:
            out.append(
                f"| {r['share'] * 100:.1f} % | {r['pages']} | {r['fig']} | {r['tab']} | "
                f"{r['ns_plain']:.3f} → {r['ns_pp']:.3f} | {r['type']} | "
                f"{r['title'][:100]} |"
            )
        out.append("")
    return "\n".join(out)


TEX = [
    ("\\", r"\textbackslash{}"),
    ("&", r"\&"),
    ("%", r"\%"),
    ("#", r"\#"),
    ("_", r"\_"),
    ("$", r"\$"),
    ("–", "--"),
    ("—", "---"),
    ("®", ""),
    ("’", "'"),
    ("‘", "`"),
]


def tex_escape(s):
    for a, b in TEX:
        s = s.replace(a, b)
    return s


def tex_bin(label):
    return label.replace(" – ", "--").replace("> ", "$>$\\,")


def latex(results, outdir):
    """table bodies for the paper's appendix (rows only, no environments)."""
    os.makedirs(outdir, exist_ok=True)
    ns_mark = "$^{\\mathrm{ns}}$"
    # plain vs +PP
    lines = []
    for tag in CORP:
        rows, total, _ = results[tag]["gain"]
        lines.append(f"\\multirow{{7}}{{*}}{{\\rotatebox{{90}}{{{tag}}}}}")
        for r in rows + [total]:
            n, w = r["NS"], r["WER"]
            if r["bin"] == "all":
                lines.append("\\cmidrule(lr){2-10}")
            cells = []
            for x in (n, w):
                ci = f"{x['ci']:.4f}".lstrip("0")
                cells.append(
                    f"{x['plain']:.4f} & ${x['delta']:+.4f}$"
                    f"{'' if x['p_holm'] < ALPHA else ns_mark}"
                    f"\\,{{\\scriptsize$\\pm${ci}}} & {x['dz']:.2f}"
                )
            lines.append(
                f" & {tex_bin(r['bin'])} & {r['n']:,} & {cells[0]} & "
                f"{n['improved'] * 100:.0f}\\,/\\,{n['worse'] * 100:.0f} & {cells[1]} \\\\"
            )
        if tag == "LS":
            lines.append("\\midrule")
    with open(os.path.join(outdir, "density_gain_rows.tex"), "w") as fh:
        fh.write("\n".join(lines) + "\n")
    # all systems
    mark = {"*": "$^{\\ast}$", "‡": "$^{\\ddagger}$", "ns": ns_mark}
    for lbl in ("NS", "WER"):
        lines = []
        for tag in CORP:
            lines.append(f"\\multirow{{7}}{{*}}{{\\rotatebox{{90}}{{{tag}}}}}")
            for r in results[tag]["systems"]["rows"][lbl]:
                cells = []
                for n, _ in SYSTEMS:
                    c = f"{r['mean'][n]:.4f}"
                    c = f"\\textbf{{{c}}}" if n == r["best"] else c
                    cells.append(c + (mark[r["mark"][n]] if n != "GROBID+PP" else ""))
                if r["bin"] == "all":
                    lines.append("\\cmidrule(lr){2-9}")
                lines.append(
                    f" & {tex_bin(r['bin'])} & {r['n']:,} & "
                    + " & ".join(cells)
                    + " \\\\"
                )
            if tag == "LS":
                lines.append("\\midrule")
        with open(
            os.path.join(outdir, f"density_systems_{lbl.lower()}_rows.tex"), "w"
        ) as fh:
            fh.write("\n".join(lines) + "\n")
    # densest documents
    lines = []
    short = {"research-article": "research", "review-article": "review"}
    for tag in CORP:
        lines.append(f"\\multicolumn{{6}}{{l}}{{\\emph{{{NAME[tag]}}}}} \\\\")
        for r in results[tag]["ends"]["densest"]:
            title = r["title"]
            if len(title) > 62:
                title = title[:60].rsplit(" ", 1)[0] + " ..."
            lines.append(
                f"{r['share'] * 100:.1f} & {r['pages']} & {r['fig']}\\,/\\,{r['tab']} & "
                f"{r['ns_plain']:.3f} $\\to$ {r['ns_pp']:.3f} & "
                f"{short.get(r['type'], r['type'])} & {tex_escape(title)} \\\\"
            )
        if tag == "LS":
            lines.append("\\midrule")
    with open(os.path.join(outdir, "density_densest_rows.tex"), "w") as fh:
        fh.write("\n".join(lines) + "\n")


def main():
    results = {
        tag: {
            "scores": score_comparison(tag),
            "gain": gain_table(tag),
            "systems": systems_table(tag),
            "ends": ends_of_scale(tag),
        }
        for tag in CORP
    }
    print(markdown(results))
    if "--latex" in sys.argv:
        latex(results, sys.argv[sys.argv.index("--latex") + 1])
    if "--json" in sys.argv:
        with open(sys.argv[sys.argv.index("--json") + 1], "w") as fh:
            json.dump(
                {
                    "bins": LABELS,
                    "cut_points_percent": [float(c * 100) for c in CUTS],
                    **{
                        tag: {
                            "scores": results[tag]["scores"],
                            "gain_rows": results[tag]["gain"][0],
                            "gain_all": results[tag]["gain"][1],
                            "trend": results[tag]["gain"][2],
                            "systems": results[tag]["systems"],
                            "ends": results[tag]["ends"],
                        }
                        for tag in CORP
                    },
                },
                fh,
                indent=1,
            )


if __name__ == "__main__":
    main()
