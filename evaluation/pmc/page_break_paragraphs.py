#!/usr/bin/env python3
"""How much of the paragraph-precision gap is a page-break artefact?

The vision-based parsers emit page-level output, so a paragraph that runs
across a page break reaches the scorer as two blocks; the second one has no
gold partner and lowers paragraph precision. GROBID labels one document-level
token stream and does not pay that price by construction. This script bounds
the effect without touching the reference:

  none          the scored projection as it is (control: reproduces the
                projfix *_struct.json aggregates)
  continuation  merge paragraph k into k+1 whenever k does not end in a
                terminal character and k+1 starts in lower case (or k ends in
                a hyphen); applied to every system, so it also merges genuine
                mid-page fragments and is an UPPER bound on the seam effect
  seam          the same rule, but only where k and k+1 are the last and
                first body blocks of consecutive pages in the system's raw
                output (MinerU ``page_idx``, Docling ``prov.page_no``,
                dots.ocr page breaks reconstructed as in its converter)

Scoring is structure_eval.evaluate on the modified prediction text, so every
metric of the structural suite is recomputed; the summary reports paragraph
precision and recall, the number of merges and, per arm, the paired Wilcoxon
of GROBID+PP against each system on paragraph precision.

Usage:
  python evaluation/pmc/page_break_paragraphs.py --gold <gold_txt_dir> \
      --system NAME=<txt_dir>[:FORMAT=<raw_dir>] ... \
      [--exclude <json list of stems>] --out-dir <dir> [--workers N]

FORMAT is mineru, docling or dots; omitted for systems without page
information (GROBID, GROBID+PP, olmOCR), which get the none and continuation
arms only. For dots the raw dir must sit next to the txt dir's
``_page_order.tsv`` (page counts), as written by convert_dotsOcr_output.py.
"""

import argparse
import glob
import json
import math
import os
import re
import sys
from multiprocessing import Pool, cpu_count

import numpy as np
from scipy.stats import wilcoxon

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..")))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "output-processing"))

from grobid_alignment_utils.latex_normalization import normalize_latex  # noqa: E402
from grobid_alignment_utils.projection import strip_markdown_emphasis  # noqa: E402
from grobid_alignment_utils.text_normalization import normalize_text_full  # noqa: E402
import structure_eval  # noqa: E402
from convert_dotsOcr_output import _page_breaks, restore_page_order  # noqa: E402

ARMS = ("none", "continuation", "seam")
TERMINAL = set('.!?:;)]}"\'”’…')
SEAM_KEY_CHARS = 120  # normalised characters identifying a block at a seam


# --- the merge rule ---------------------------------------------------------
def continues(prev, nxt):
    """True if ``nxt`` reads as the continuation of ``prev``."""
    p, n = prev.rstrip(), nxt.lstrip()
    if not p or not n:
        return False
    if p.endswith("-"):
        return n[0].isalpha()
    return p[-1] not in TERMINAL and n[0].islower()


def merge_text(text, seams=None):
    """Apply the rule to the projected text; returns (new_text, n_merges).

    ``seams`` is None (merge anywhere the rule fires) or a set of
    (key_prev, key_next) pairs of normalised prefixes; then only those pairs
    are candidates.
    """
    out, merges = [], 0
    last = None  # index in ``out`` of the previous paragraph line, None after a heading
    for line in text.splitlines():
        if line.startswith("## "):
            out.append(line)
            last = None
            continue
        if not line.strip():
            # blank lines separate paragraphs in some projections (GROBID,
            # olmOCR) and not in others; the scorer ignores them either way
            out.append(line)
            continue
        if last is not None:
            prev = out[last]
            if continues(prev, line) and (
                seams is None or (_key(prev), _key(line)) in seams
            ):
                out[last] = prev.rstrip() + ("" if prev.rstrip().endswith("-") else " ") + line.lstrip()
                merges += 1
                continue
        out.append(line)
        last = len(out) - 1
    return "\n".join(out), merges


def _key(s):
    return normalize_text_full(s)[:SEAM_KEY_CHARS]


# --- page seams from the raw outputs ---------------------------------------
def _block_text(s):
    # the converters' per-block transforms, so the key matches the projected line
    return strip_markdown_emphasis(normalize_latex(" ".join((s or "").split())))


def _seams_from_pages(pages):
    """pages: list of lists of body-block texts in reading order -> seam set."""
    seams, last = set(), None
    for blocks in pages:
        if not blocks:
            continue
        if last is not None:
            seams.add((_key(last), _key(blocks[0])))
        last = blocks[-1]
    return seams


def seams_mineru(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    pages = {}
    for b in data:
        if b.get("type") != "text" or b.get("text_level"):
            continue
        t = _block_text(b.get("text"))
        if t:
            pages.setdefault(int(b.get("page_idx", 0)), []).append(t)
    return _seams_from_pages([pages[k] for k in sorted(pages)])


def seams_docling(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)["document"]["json_content"]
    pages = {}
    for child in data.get("body", {}).get("children", []):
        ref = child.get("$ref")
        if not ref:
            continue
        _, arr, idx = ref.split("/")
        item = data[arr][int(idx)]
        if item.get("label") not in ("text", "list_item"):
            continue
        t = _block_text(item.get("orig"))
        prov = item.get("prov") or []
        if not t or not prov:
            continue
        pages.setdefault(int(prov[0].get("page_no", 0)), []).append(t)
    return _seams_from_pages([pages[k] for k in sorted(pages)])


def seams_dots(path, n_pages):
    with open(path, encoding="utf-8") as f:
        blocks = json.load(f)
    blocks, _ = restore_page_order(blocks, n_pages)
    starts = set()
    if n_pages and n_pages > 1:
        cand = _page_breaks(blocks)
        starts = {i for _, i in cand[: n_pages - 1]}
    pages, cur = [], []
    for i, b in enumerate(blocks):
        if i in starts:
            pages.append(cur)
            cur = []
        if b.get("category", "").strip() in ("Text", "List-item"):
            t = _block_text(b.get("text"))
            if t:
                cur.append(t)
    pages.append(cur)
    return _seams_from_pages(pages)


def raw_index(fmt, raw_dir, txt_dir):
    """stem -> (raw path, extra) for the seam extractor of ``fmt``."""
    if fmt == "mineru":
        files = glob.glob(os.path.join(raw_dir, "**", "*_content_list.json"), recursive=True)
        return {os.path.basename(p)[: -len("_content_list.json")]: (p, None) for p in files}
    if fmt == "docling":
        files = glob.glob(os.path.join(raw_dir, "*.json"))
        return {os.path.splitext(os.path.basename(p))[0]: (p, None) for p in files}
    if fmt == "dots":
        pages = {}
        tsv = os.path.join(txt_dir, "_page_order.tsv")
        if os.path.exists(tsv):
            with open(tsv, encoding="utf-8") as f:
                next(f)
                for line in f:
                    doc, n, _ = line.rstrip("\n").split("\t")
                    pages[doc] = int(n) if n.isdigit() else None
        files = glob.glob(os.path.join(raw_dir, "*.json"))
        return {
            os.path.splitext(os.path.basename(p))[0]: (p, pages.get(os.path.splitext(os.path.basename(p))[0]))
            for p in files
        }
    raise ValueError(fmt)


SEAM_FN = {"mineru": lambda p, x: seams_mineru(p), "docling": lambda p, x: seams_docling(p), "dots": seams_dots}


# --- per-document work ------------------------------------------------------
def _one(task):
    stem, gold_path, pred_path, fmt, raw = task
    try:
        with open(gold_path, encoding="utf-8", errors="replace") as f:
            gold = f.read()
        with open(pred_path, encoding="utf-8", errors="replace") as f:
            pred = f.read()
        rows = {}
        rows["none"] = structure_eval.evaluate(gold, pred) | {"merges": 0, "seams": 0}
        merged, n = merge_text(pred)
        rows["continuation"] = structure_eval.evaluate(gold, merged) | {"merges": n, "seams": 0}
        if fmt:
            seams = SEAM_FN[fmt](raw[0], raw[1]) if raw else set()
            merged, n = merge_text(pred, seams)
            rows["seam"] = structure_eval.evaluate(gold, merged) | {"merges": n, "seams": len(seams)}
        for r in rows.values():
            r["file"] = stem
        return stem, rows, None
    except Exception as e:  # noqa: BLE001
        return stem, None, f"{stem}: {e!r}"


def run_system(name, txt_dir, fmt, raw_dir, gold, exclude, workers):
    pf = {os.path.splitext(f)[0]: os.path.join(txt_dir, f) for f in os.listdir(txt_dir) if f.endswith(".txt")}
    raws = raw_index(fmt, raw_dir, txt_dir) if fmt else {}
    stems = sorted((set(gold) & set(pf)) - exclude)
    tasks = [(s, gold[s], pf[s], fmt, raws.get(s)) for s in stems]
    missing_raw = sum(1 for s in stems if fmt and s not in raws)
    per_arm = {a: [] for a in ARMS if a != "seam" or fmt}
    failed = []
    with Pool(workers) as pool:
        for _, rows, err in pool.imap_unordered(_one, tasks, chunksize=16):
            if err:
                failed.append(err)
                continue
            for a, r in rows.items():
                per_arm[a].append(r)
    for rows in per_arm.values():
        rows.sort(key=lambda r: r["file"])
    print(f"{name}: {len(stems)} documents, {len(failed)} failed, {missing_raw} without raw output", file=sys.stderr)
    for e in failed[:5]:
        print("   ", e, file=sys.stderr)
    return per_arm, failed, missing_raw


def aggregate(rows):
    agg = {}
    for m in structure_eval.METRICS:
        vals = [r[m] for r in rows if r[m] is not None and not math.isnan(r[m])]
        agg[m] = round(float(np.mean(vals)), 4) if vals else None
    for c in structure_eval.COUNTS + ["merges", "seams"]:
        agg[c] = int(sum(r[c] for r in rows))
    agg["n_docs"] = len(rows)
    agg["docs_with_merge"] = int(sum(1 for r in rows if r["merges"]))
    return agg


def paired(ref_rows, sys_rows, metric="para_precision"):
    a = {r["file"]: r[metric] for r in ref_rows}
    b = {r["file"]: r[metric] for r in sys_rows}
    common = [k for k in a if k in b and a[k] is not None and b[k] is not None]
    d = np.array([a[k] - b[k] for k in common], dtype=float)
    if len(d) < 10:
        return {"n": len(d)}
    try:
        p = float(wilcoxon(d, zero_method="wilcox").pvalue) if np.any(d != 0) else 1.0
    except ValueError:
        p = float("nan")
    return {"n": int(len(d)), "mean_diff": round(float(d.mean()), 4), "p": p}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--gold", required=True)
    ap.add_argument("--system", action="append", required=True, help="NAME=txt_dir[:FORMAT=raw_dir]")
    ap.add_argument("--reference-system", default="GROBID+PP", help="system the paired tests compare against")
    ap.add_argument("--exclude", help="JSON list of document stems to leave out")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--workers", type=int, default=None)
    a = ap.parse_args()

    gold = {os.path.splitext(f)[0]: os.path.join(a.gold, f) for f in os.listdir(a.gold) if f.endswith(".txt")}
    exclude = set()
    if a.exclude:
        with open(a.exclude, encoding="utf-8") as f:
            exclude = set(json.load(f))
    workers = a.workers or max(1, cpu_count() - 2)
    os.makedirs(a.out_dir, exist_ok=True)

    results = {}
    for spec in a.system:
        name, rest = spec.split("=", 1)
        fmt = raw_dir = None
        m = re.match(r"^(.*?):(mineru|docling|dots)=(.*)$", rest)
        if m:
            rest, fmt, raw_dir = m.group(1), m.group(2), m.group(3)
        per_arm, failed, missing_raw = run_system(name, rest, fmt, raw_dir, gold, exclude, workers)
        results[name] = {"arms": per_arm, "failed": failed, "missing_raw": missing_raw}
        with open(os.path.join(a.out_dir, f"{name}.json"), "w", encoding="utf-8") as f:
            json.dump(
                {a_: {"aggregate": aggregate(rows), "per_doc": rows} for a_, rows in per_arm.items()}
                | {"failed": failed, "missing_raw": missing_raw},
                f,
                indent=1,
            )

    ref = results.get(a.reference_system, {}).get("arms", {})
    summary = []
    for name, res in results.items():
        for arm, rows in res["arms"].items():
            agg = aggregate(rows)
            row = {"system": name, "arm": arm} | {k: agg[k] for k in ("n_docs", "para_precision", "para_recall", "sec_f1", "n_pred_paragraphs", "merges", "docs_with_merge", "seams")}
            if name != a.reference_system and ref:
                # the reference under the same arm where it exists, else unmerged
                ref_rows = ref.get(arm) or ref.get("none")
                row["vs_ref_para_precision"] = paired(ref_rows, rows, "para_precision")
                row["vs_ref_para_recall"] = paired(ref_rows, rows, "para_recall")
            summary.append(row)
    with open(os.path.join(a.out_dir, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=1)

    hdr = f"{'system':<12}{'arm':<14}{'n':>6}{'Para P':>9}{'Para R':>9}{'Sec F1':>9}{'pred par.':>11}{'merges':>8}{'docs':>6}{'seams':>7}{'dP vs ref':>11}{'p':>10}"
    print(hdr)
    for r in summary:
        t = r.get("vs_ref_para_precision") or {}
        dp = f"{t['mean_diff']:+.4f}" if "mean_diff" in t else ""
        p = f"{t['p']:.1e}" if "p" in t else ""
        print(
            f"{r['system']:<12}{r['arm']:<14}{r['n_docs']:>6}{r['para_precision']:>9.4f}{r['para_recall']:>9.4f}"
            f"{r['sec_f1']:>9.4f}{r['n_pred_paragraphs']:>11}{r['merges']:>8}{r['docs_with_merge']:>6}{r['seams']:>7}{dp:>11}{p:>10}"
        )


if __name__ == "__main__":
    main()
