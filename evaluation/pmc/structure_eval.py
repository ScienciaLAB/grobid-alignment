#!/usr/bin/env python3
"""Section-aware structural evaluation of projected body text.

Input format (gold and predictions alike): UTF-8 text, section titles on lines
starting with ``## ``, one body paragraph per non-blank line. Flat (no nesting).
Paragraphs before the first title form an untitled section.

Per document:
  sec_precision / sec_recall / sec_f1  section detection (1-to-1 Hungarian match
                                        on normalised-title similarity >= SEC_THR)
  sec_order_tau                         Kendall tau_b over MATCHED sections only
                                        (NaN if < 2 matched)
  para_assign_acc                       paragraph->section assignment accuracy:
                                        over matched paragraphs whose gold section
                                        is itself matched, the fraction placed in
                                        the predicted section that matches their
                                        gold section (NaN if none)
  para_within_tau                       tau_b per matched section over its
                                        correctly placed paragraphs, paragraph-
                                        weighted mean (NaN if no section has >= 2)
  para_precision / para_recall          predicted / gold paragraphs with a match
Raw counts are emitted so any aggregate can be recomputed.

Usage:
  python evaluation/pmc/structure_eval.py <gold_dir> <pred_dir> --out <json> [--workers N]
"""

import argparse
import json
import math
import os
import sys
from multiprocessing import Pool, cpu_count

import numpy as np
from rapidfuzz import fuzz, process
from scipy.optimize import linear_sum_assignment
from scipy.stats import kendalltau

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from grobid_alignment_utils.text_normalization import (  # noqa: E402
    normalize_section_title,
    normalize_text_full,
)

SEC_THR = 0.80  # title similarity to accept a section match
PARA_THR = 0.70  # prefix similarity to accept a paragraph match
PARA_PREFIX = 200  # normalised characters used to match paragraphs
MIN_PARA_CHARS = 30  # blocks shorter than this are ignored (as in evaluation_script)

METRICS = [
    "sec_precision",
    "sec_recall",
    "sec_f1",
    "sec_order_tau",
    "para_assign_acc",
    "para_within_tau",
    "para_precision",
    "para_recall",
]
COUNTS = [
    "n_gold_sections",
    "n_pred_sections",
    "n_matched_sections",
    "n_gold_paragraphs",
    "n_pred_paragraphs",
    "n_matched_paragraphs",
    "n_assignable_paragraphs",
    "n_correctly_placed",
]


def parse(text):
    """-> list of (title, [paragraph, ...]); title '' for the untitled lead section."""
    sections, title, paras = [], "", []
    for line in text.splitlines():
        if line.startswith("## "):
            if title or paras:
                sections.append((title, paras))
            title, paras = normalize_section_title(line[3:]), []
        elif line.strip():
            p = normalize_text_full(line)
            if len(p) >= MIN_PARA_CHARS:
                paras.append(p)
    if title or paras:
        sections.append((title, paras))
    return sections


POS_EPS = 0.01  # tie-breaker: prefer the positionally closer candidate among equals


def _match(a, b, thr, scorer=fuzz.ratio):
    """1-to-1 Hungarian matching of lists a, b on scorer similarity; returns {ia: ib}.

    Ties (e.g. duplicate section titles such as repeated "Results") are broken
    by relative position in the document: cost = (1 - sim) + POS_EPS * |pos_a - pos_b|.
    """
    if not a or not b:
        return {}
    sim = process.cdist(a, b, scorer=scorer, workers=1) / 100.0
    pa = np.arange(len(a)) / max(1, len(a) - 1)
    pb = np.arange(len(b)) / max(1, len(b) - 1)
    cost = (1.0 - sim) + POS_EPS * np.abs(pa[:, None] - pb[None, :])
    rows, cols = linear_sum_assignment(cost)
    return {int(i): int(j) for i, j in zip(rows, cols) if sim[i, j] >= thr}


def _tau(x, y):
    if len(x) < 2:
        return float("nan")
    t, _ = kendalltau(x, y)
    return float("nan") if t is None or math.isnan(t) else float(t)


def evaluate(gold_text, pred_text):
    g, p = parse(gold_text), parse(pred_text)

    # --- sections -----------------------------------------------------------
    g_titles = [t for t, _ in g]
    p_titles = [t for t, _ in p]
    # titled sections are matched on title similarity; the untitled lead
    # sections (title '') match each other iff both exist
    g_titled = [i for i, t in enumerate(g_titles) if t]
    p_titled = [i for i, t in enumerate(p_titles) if t]
    m = _match(
        [g_titles[i] for i in g_titled], [p_titles[i] for i in p_titled], SEC_THR
    )
    sec_map = {g_titled[i]: p_titled[j] for i, j in m.items()}
    if "" in g_titles and "" in p_titles:
        sec_map[g_titles.index("")] = p_titles.index("")
    n_gs, n_ps, n_ms = len(g), len(p), len(sec_map)
    sec_p = n_ms / n_ps if n_ps else (1.0 if n_gs == 0 else 0.0)
    sec_r = n_ms / n_gs if n_gs else (1.0 if n_ps == 0 else 0.0)
    sec_f1 = 2 * sec_p * sec_r / (sec_p + sec_r) if (sec_p + sec_r) else 0.0
    gi = sorted(sec_map)
    sec_tau = _tau(gi, [sec_map[i] for i in gi])

    # --- paragraphs ---------------------------------------------------------
    g_paras = [
        (si, pi, para) for si, (_, ps) in enumerate(g) for pi, para in enumerate(ps)
    ]
    p_paras = [
        (si, pi, para) for si, (_, ps) in enumerate(p) for pi, para in enumerate(ps)
    ]
    pm = _match(
        [x[2][:PARA_PREFIX] for x in g_paras],
        [x[2][:PARA_PREFIX] for x in p_paras],
        PARA_THR,
    )
    n_gp, n_pp, n_mp = len(g_paras), len(p_paras), len(pm)
    para_p = n_mp / n_pp if n_pp else (1.0 if n_gp == 0 else 0.0)
    para_r = n_mp / n_gp if n_gp else (1.0 if n_pp == 0 else 0.0)

    assignable = correct = 0
    placed = {}  # gold section -> list of (gold para idx, pred para idx) correctly placed
    for gidx, pidx in pm.items():
        gsec = g_paras[gidx][0]
        if gsec not in sec_map:
            continue
        assignable += 1
        if p_paras[pidx][0] == sec_map[gsec]:
            correct += 1
            placed.setdefault(gsec, []).append((g_paras[gidx][1], p_paras[pidx][1]))
    assign_acc = correct / assignable if assignable else float("nan")

    w_sum, w_tot = 0.0, 0
    for pairs in placed.values():
        if len(pairs) >= 2:
            t = _tau([a for a, _ in pairs], [b for _, b in pairs])
            if not math.isnan(t):
                w_sum += t * len(pairs)
                w_tot += len(pairs)
    within_tau = w_sum / w_tot if w_tot else float("nan")

    return {
        "sec_precision": sec_p,
        "sec_recall": sec_r,
        "sec_f1": sec_f1,
        "sec_order_tau": sec_tau,
        "para_assign_acc": assign_acc,
        "para_within_tau": within_tau,
        "para_precision": para_p,
        "para_recall": para_r,
        "n_gold_sections": n_gs,
        "n_pred_sections": n_ps,
        "n_matched_sections": n_ms,
        "n_gold_paragraphs": n_gp,
        "n_pred_paragraphs": n_pp,
        "n_matched_paragraphs": n_mp,
        "n_assignable_paragraphs": assignable,
        "n_correctly_placed": correct,
    }


def _one(task):
    name, gpath, ppath = task
    try:
        with (
            open(gpath, encoding="utf-8", errors="replace") as f1,
            open(ppath, encoding="utf-8", errors="replace") as f2,
        ):
            r = evaluate(f1.read(), f2.read())
        r["file"] = name
        return r, None
    except Exception as e:  # noqa: BLE001
        return None, f"{name}: {e}"


def evaluate_dirs(gold_dir, pred_dir, workers=None):
    gf = {
        os.path.splitext(f)[0]: os.path.join(gold_dir, f)
        for f in os.listdir(gold_dir)
        if f.endswith(".txt")
    }
    pf = {
        os.path.splitext(f)[0]: os.path.join(pred_dir, f)
        for f in os.listdir(pred_dir)
        if f.endswith(".txt")
    }
    common = sorted(set(gf) & set(pf))
    tasks = [(n, gf[n], pf[n]) for n in common]
    workers = workers or max(1, cpu_count() - 2)
    rows, failed = [], []
    with Pool(workers) as pool:
        for r, err in pool.imap_unordered(_one, tasks, chunksize=16):
            (failed if err else rows).append(err or r)
    rows.sort(key=lambda r: r["file"])
    agg = {}
    for m in METRICS:
        vals = [r[m] for r in rows if not math.isnan(r[m])]
        agg[m] = round(float(np.mean(vals)), 4) if vals else None
        agg[m + "_n"] = len(vals)
        agg[m + "_nan"] = len(rows) - len(vals)
    for c in COUNTS:
        agg[c] = int(sum(r[c] for r in rows))
    agg["n_docs"] = len(rows)
    agg["n_docs_failed"] = len(failed)
    agg["n_gold_only"] = len(set(gf) - set(pf))
    # JSON has no NaN: store None per document
    for r in rows:
        for m in METRICS:
            r[m] = None if math.isnan(r[m]) else round(r[m], 4)
    return {"aggregate": agg, "per_doc": rows, "failed": failed}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("gold_dir")
    ap.add_argument("pred_dir")
    ap.add_argument("--out", required=True)
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()
    res = evaluate_dirs(a.gold_dir, a.pred_dir, a.workers)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res["aggregate"], indent=2))
