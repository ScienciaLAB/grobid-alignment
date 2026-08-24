#!/usr/bin/env python3
"""Perturbation test for structure_eval: score perturbed gold vs original gold.

200 random gold documents (seed 0; >= 4 titled sections, >= 12 paragraphs).
Each perturbation is applied alone; the table reports mean metric values, so a
metric that does not move (1.0) is blind to that perturbation. The two old
metrics from evaluation_script.py are scored on the same perturbations.

Usage: python evaluation/pmc/structure_perturbation_test.py <gold_dir> [--n 200] [--md out.md]
"""

import argparse
import math
import os
import random
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from evaluation.pmc.structure_eval import METRICS, evaluate  # noqa: E402
from evaluation.pmc.evaluation_script import (  # noqa: E402
    header_reading_order_score,
    paragraph_lcs_score,
)

FAKE_CAPTION = (
    "Figure 1. Schematic overview of the experimental workflow showing sample "
    "preparation, incubation at room temperature for twenty four hours, "
    "measurement with the instrument described in the methods section and "
    "statistical analysis of the resulting data using the software package."
)


def parse_raw(text):
    """Keep raw lines so we can re-serialise: [(title_line or None, [para_lines])]."""
    secs, title, paras = [], None, []
    for line in text.splitlines():
        if line.startswith("## "):
            if title is not None or paras:
                secs.append((title, paras))
            title, paras = line, []
        elif line.strip():
            paras.append(line)
    if title is not None or paras:
        secs.append((title, paras))
    return secs


def serialise(secs):
    out = []
    for title, paras in secs:
        if title is not None:
            out.append(title)
        out.extend(paras)
    return "\n".join(out) + "\n"


def deep(secs):
    return [(t, list(p)) for t, p in secs]


def rich_sections(secs):
    """indices of titled sections with >= 2 paragraphs."""
    return [i for i, (t, p) in enumerate(secs) if t is not None and len(p) >= 2]


def P1_swap_adjacent_paras(secs, rng):
    s = deep(secs)
    i = rng.choice(rich_sections(s))
    p = s[i][1]
    k = rng.randrange(len(p) - 1)
    p[k], p[k + 1] = p[k + 1], p[k]
    return s


def P2_move_para_to_neighbour(secs, rng):
    s = deep(secs)
    cands = [i for i in rich_sections(s) if i > 0 and s[i - 1][0] is not None]
    i = rng.choice(cands)
    para = s[i][1].pop(rng.randrange(len(s[i][1])))
    s[i - 1][1].append(para)  # appended to the END of the previous section
    return s


def P3_merge_sections(secs, rng):
    s = deep(secs)
    cands = [
        i for i in range(1, len(s)) if s[i][0] is not None and s[i - 1][0] is not None
    ]
    i = rng.choice(cands)
    merged = (s[i - 1][0], s[i - 1][1] + s[i][1])
    return s[: i - 1] + [merged] + s[i + 1 :]


def P4_append_fake_caption(secs, rng):
    s = deep(secs)
    i = rng.choice(rich_sections(s))
    s[i][1].append(FAKE_CAPTION)
    return s


def P5_drop_para(secs, rng):
    s = deep(secs)
    i = rng.choice(rich_sections(s))
    s[i][1].pop(rng.randrange(len(s[i][1])))
    return s


def P6_swap_adjacent_sections(secs, rng):
    s = deep(secs)
    cands = [
        i for i in range(len(s) - 1) if s[i][0] is not None and s[i + 1][0] is not None
    ]
    i = rng.choice(cands)
    s[i], s[i + 1] = s[i + 1], s[i]
    return s


PERTURBATIONS = [
    ("P0 identity", lambda s, r: deep(s)),
    ("P1 swap two adjacent paragraphs (same section)", P1_swap_adjacent_paras),
    ("P2 move one paragraph to the previous section", P2_move_para_to_neighbour),
    ("P3 merge two adjacent sections (drop 2nd title)", P3_merge_sections),
    ("P4 append a fake caption paragraph", P4_append_fake_caption),
    ("P5 drop one paragraph", P5_drop_para),
    ("P6 swap two adjacent sections", P6_swap_adjacent_sections),
]

# required behaviour: metric -> set of perturbations that must move it (< 1);
# under every other perturbation it must stay at 1.0. Assignment accuracy is
# restricted to paragraphs whose gold section is matched, so a merged section
# (P3) is charged once, in section recall, not again in assignment.
EXPECT = {
    "sec_precision": set(),  # no perturbation adds a spurious section
    "sec_recall": {"P3"},
    "sec_f1": {"P3"},
    "sec_order_tau": {"P6"},
    "para_assign_acc": {"P2"},
    "para_within_tau": {"P1"},
    "para_precision": {"P4"},
    "para_recall": {"P5"},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("gold_dir")
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--md", default=None)
    a = ap.parse_args()
    rng = random.Random(0)
    files = sorted(f for f in os.listdir(a.gold_dir) if f.endswith(".txt"))
    rng.shuffle(files)
    docs = []
    for f in files:
        text = open(
            os.path.join(a.gold_dir, f), encoding="utf-8", errors="replace"
        ).read()
        secs = parse_raw(text)
        titled = [s for s in secs if s[0] is not None]
        n_par = sum(len(p) for _, p in secs)
        if (
            len(titled) >= 4
            and n_par >= 12
            and len(rich_sections(secs)) >= 2
            and any(i > 0 and secs[i - 1][0] is not None for i in rich_sections(secs))
        ):
            docs.append(secs)
        if len(docs) >= a.n:
            break
    print(f"{len(docs)} documents selected", file=sys.stderr)

    table = {}
    for pi, (name, fn) in enumerate(PERTURBATIONS):
        vals = {m: [] for m in METRICS}
        old_h, old_p = [], []
        for di, secs in enumerate(docs):
            gold = serialise(secs)
            pert = serialise(fn(secs, random.Random(1000 * pi + di)))
            r = evaluate(gold, pert)
            for m in METRICS:
                if not math.isnan(r[m]):
                    vals[m].append(r[m])
            old_h.append(header_reading_order_score(gold, pert))
            old_p.append(paragraph_lcs_score(gold, pert)[0])
        table[name] = {
            m: float(np.mean(v)) if v else float("nan") for m, v in vals.items()
        }
        table[name]["old_header_re_order"] = float(np.mean(old_h))
        table[name]["old_paragraph_re_order"] = float(np.mean(old_p))

    cols = METRICS + ["old_header_re_order", "old_paragraph_re_order"]
    lines = [
        "| perturbation | " + " | ".join(cols) + " |",
        "|---|" + "---|" * len(cols),
    ]
    for name in table:
        lines.append(
            f"| {name} | " + " | ".join(f"{table[name][c]:.3f}" for c in cols) + " |"
        )
    md = "\n".join(lines)
    print(md)

    # --- required behaviour check ------------------------------------------
    ok = True
    for m, movers in EXPECT.items():
        for name in table:
            tag = name.split()[0]
            v = table[name][m]
            if tag == "P0" or tag not in movers:
                if not (v > 0.999):
                    print(f"FAIL {m} moved under {name}: {v:.3f}", file=sys.stderr)
                    ok = False
            else:
                if not (v < 0.99):
                    print(
                        f"FAIL {m} did NOT move under {name}: {v:.3f}", file=sys.stderr
                    )
                    ok = False
    print("REQUIRED BEHAVIOUR:", "PASS" if ok else "FAIL", file=sys.stderr)
    if a.md:
        with open(a.md, "w", encoding="utf-8") as f:
            f.write(md + "\n")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
