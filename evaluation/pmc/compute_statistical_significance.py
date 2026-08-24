"""Statistical relevance of the evaluated systems.

Reads the per-document evaluation JSONs produced by ``evaluation_script.py``
(each file has an ``aggregate`` block and a ``per_doc`` list) and computes, for
every dataset and system:

* descriptive statistics per metric: mean, sample standard deviation, standard
  error of the mean and a 95% confidence interval (Student's t);
* pairwise statistical significance between systems. Because every system is
  run on the *same* documents, the comparisons are **paired**: for each metric
  we restrict to the documents both systems processed and run a paired t-test
  and a Wilcoxon signed-rank test, together with the paired effect size
  (Cohen's d_z). p-values are Holm-corrected across the pairs of a given
  metric/dataset to control the family-wise error rate.

Usage::

    python -m evaluation.pmc.compute_statistical_significance \
        --results-dir evaluation/pmc/results \
        --out-dir evaluation/pmc/statistics

Outputs (per dataset) a ``*_descriptive.json``, a ``*_pairwise.json`` and a
human-readable ``*_report.md``.
"""

import argparse
import json
import math
import os
from collections import defaultdict
from glob import glob
from itertools import combinations

import numpy as np
from scipy import stats

# Metric -> whether a higher value is better. wer/cer are error/distance
# metrics (lower is better); everything else is a score (higher is better).
# precision/recall/f1 (computed on set(tokens), which collapses repeated
# tokens) and coverage are intentionally excluded from the reported tables.
METRIC_DIRECTION = {
    "normalized_similarity": "higher",
    "rouge_l": "higher",
    "header_re_order": "higher",
    "paragraph_re_order": "higher",
    "wer": "lower",
    "cer": "lower",
}

# Section-aware structural metrics produced by structure_eval.py
# (selected with --metric-set structure). All are scores (higher is better).
STRUCTURE_METRIC_DIRECTION = {
    "sec_precision": "higher",
    "sec_recall": "higher",
    "sec_f1": "higher",
    "sec_order_tau": "higher",
    "para_assign_acc": "higher",
    "para_within_tau": "higher",
    "para_precision": "higher",
    "para_recall": "higher",
}
STRUCTURE_PRIMARY_METRIC = "sec_f1"

# The metric used to rank systems in the report summary.
PRIMARY_METRIC = "normalized_similarity"

# Recognised dataset prefixes (longest match wins).
DATASET_PREFIXES = ["pmc_CS_2595", "pmc_oa_2000"]

ALPHA = 0.05


def parse_dataset_and_system(filename):
    """Split ``pmc_CS_2595_grobid_eval_dev.json`` into (dataset, system)."""
    stem = os.path.basename(filename)
    if stem.endswith(".json"):
        stem = stem[: -len(".json")]
    dataset = None
    for prefix in sorted(DATASET_PREFIXES, key=len, reverse=True):
        if stem.startswith(prefix):
            dataset = prefix
            stem = stem[len(prefix) :].lstrip("_")
            break
    if dataset is None:
        return None, None
    # Drop the redundant "eval" token wherever it sits so that e.g.
    # "grobid_eval_dev" and "grobid_dev" collapse to the same system name.
    parts = [p for p in stem.split("_") if p and p not in ("eval", "struct")]
    system = "_".join(parts) if parts else "unknown"
    return dataset, system


def load_results(results_dir):
    """Return {dataset: {system: {file: {metric: value}}}}."""
    datasets = defaultdict(dict)
    for path in sorted(glob(os.path.join(results_dir, "*.json"))):
        # Only the stdlib (SequenceMatcher) basis: skip the rapidfuzz "_fast"
        # result files so the comparison stays on a single, consistent basis.
        if os.path.basename(path).endswith("_fast.json"):
            continue
        try:
            data = json.load(open(path, encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if not (isinstance(data, dict) and isinstance(data.get("per_doc"), list)):
            continue
        dataset, system = parse_dataset_and_system(path)
        if dataset is None:
            continue
        by_file = {}
        for row in data["per_doc"]:
            key = row.get("file")
            if key is None:
                continue
            metrics = {
                m: float(row[m])
                for m in METRIC_DIRECTION
                if m in row and row[m] is not None
            }
            # Two on-disk formats store the same stdlib similarity
            # (`SequenceMatcher.ratio()`) under different keys:
            #   * new files: `normalized_similarity` = ratio, `ned` = 1 - ratio;
            #   * old files: only `ned`, but there `ned` is MISLABELLED — it holds
            #     the ratio (similarity) itself, not the edit distance (e.g. GROBID
            #     `ned`=0.822 is its similarity, matching the reported tables).
            # Old files lack `normalized_similarity`, so this branch fires only on
            # them: copy `ned` across verbatim (do NOT flip it).
            if "normalized_similarity" not in metrics and row.get("ned") is not None:
                metrics["normalized_similarity"] = float(row["ned"])
            by_file[key] = metrics
        if system in datasets[dataset]:
            # Two files map to the same system name; keep the first, warn.
            print(
                f"[warn] duplicate system '{system}' in {dataset} from {path}, skipping"
            )
            continue
        datasets[dataset][system] = by_file
    return datasets


def describe(values):
    """Descriptive statistics with a 95% t confidence interval for the mean."""
    arr = np.asarray(values, dtype=float)
    n = int(arr.size)
    mean = float(arr.mean())
    if n > 1:
        std = float(arr.std(ddof=1))
        sem = std / math.sqrt(n)
        # two-sided 95% CI using the t distribution
        tcrit = float(stats.t.ppf(1 - ALPHA / 2, df=n - 1))
        half = tcrit * sem
    else:
        std = sem = half = 0.0
    return {
        "n": n,
        "mean": round(mean, 4),
        "std": round(std, 4),
        "sem": round(sem, 4),
        "ci95_low": round(mean - half, 4),
        "ci95_high": round(mean + half, 4),
        "ci95_margin": round(half, 4),
        "median": round(float(np.median(arr)), 4),
        "min": round(float(arr.min()), 4),
        "max": round(float(arr.max()), 4),
    }


def descriptive_stats(systems):
    """{system: {metric: describe(...)}} over each system's own documents."""
    out = {}
    for system, by_file in systems.items():
        per_metric = defaultdict(list)
        for metrics in by_file.values():
            for m, v in metrics.items():
                per_metric[m].append(v)
        out[system] = {
            m: describe(per_metric[m]) for m in METRIC_DIRECTION if per_metric[m]
        }
    return out


def holm_correction(pairs_pvalues):
    """Holm-Bonferroni. Input/desc: list of (key, p); returns {key: p_adj}."""
    ordered = sorted(pairs_pvalues, key=lambda kv: kv[1])
    m = len(ordered)
    adjusted = {}
    running_max = 0.0
    for i, (key, p) in enumerate(ordered):
        adj = min(1.0, (m - i) * p)
        running_max = max(running_max, adj)  # enforce monotonicity
        adjusted[key] = running_max
    return adjusted


def paired_comparison(a_vals, b_vals):
    """Paired t-test + Wilcoxon + Cohen's d_z on aligned value arrays."""
    a = np.asarray(a_vals, dtype=float)
    b = np.asarray(b_vals, dtype=float)
    diff = a - b
    n = int(diff.size)
    mean_diff = float(diff.mean())
    sd_diff = float(diff.std(ddof=1)) if n > 1 else 0.0

    # paired t-test
    if n > 1 and sd_diff > 0:
        t_stat, t_p = stats.ttest_rel(a, b)
        t_stat, t_p = float(t_stat), float(t_p)
    else:
        t_stat, t_p = 0.0, 1.0

    # Wilcoxon signed-rank (non-parametric); undefined when all diffs are zero.
    if np.any(diff != 0):
        try:
            w_stat, w_p = stats.wilcoxon(a, b, zero_method="wilcox", correction=False)
            w_stat, w_p = float(w_stat), float(w_p)
        except ValueError:
            w_stat, w_p = 0.0, 1.0
    else:
        w_stat, w_p = 0.0, 1.0

    cohen_dz = mean_diff / sd_diff if sd_diff > 0 else 0.0

    return {
        "n_pairs": n,
        "mean_diff": round(mean_diff, 4),
        "std_diff": round(sd_diff, 4),
        "t_stat": round(t_stat, 4),
        "t_pvalue": t_p,
        "wilcoxon_stat": round(w_stat, 4),
        "wilcoxon_pvalue": w_p,
        "cohen_dz": round(cohen_dz, 4),
    }


def pairwise_stats(systems):
    """Paired significance tests for every system pair and metric."""
    names = sorted(systems)
    result = {}
    for metric in METRIC_DIRECTION:
        entries = []
        raw_t, raw_w = [], []
        for a, b in combinations(names, 2):
            common = sorted(set(systems[a]) & set(systems[b]))
            a_vals = [
                systems[a][f][metric]
                for f in common
                if metric in systems[a][f] and metric in systems[b][f]
            ]
            b_vals = [
                systems[b][f][metric]
                for f in common
                if metric in systems[a][f] and metric in systems[b][f]
            ]
            if len(a_vals) < 2:
                continue
            comp = paired_comparison(a_vals, b_vals)
            comp["system_a"] = a
            comp["system_b"] = b
            higher = METRIC_DIRECTION[metric] == "higher"
            # "better" = the system favoured by mean_diff given the direction
            if comp["mean_diff"] == 0:
                comp["better"] = "tie"
            elif (comp["mean_diff"] > 0) == higher:
                comp["better"] = a
            else:
                comp["better"] = b
            key = f"{a}|{b}"
            raw_t.append((key, comp["t_pvalue"]))
            raw_w.append((key, comp["wilcoxon_pvalue"]))
            entries.append((key, comp))

        t_adj = holm_correction(raw_t)
        w_adj = holm_correction(raw_w)
        metric_out = {}
        for key, comp in entries:
            # p-values are kept at full precision: many are far below 1e-6 and
            # rounding would collapse them to 0.
            comp["t_pvalue_holm"] = t_adj[key]
            comp["wilcoxon_pvalue_holm"] = w_adj[key]
            comp["significant"] = bool(comp["wilcoxon_pvalue_holm"] < ALPHA)
            metric_out[key] = comp
        result[metric] = metric_out
    return result


def _arrow(metric):
    return "↑" if METRIC_DIRECTION[metric] == "higher" else "↓"


def fmt_p(p):
    """Compact p-value: scientific for small values, '<1e-300' when underflowed."""
    if p <= 0.0:
        return "<1e-300"
    if p < 1e-4:
        return f"{p:.1e}"
    return f"{p:.4f}"


def build_report(dataset, desc, pairwise):
    lines = [f"# Statistical significance — {dataset}", ""]
    systems = sorted(desc)
    lines.append(f"Systems compared: {', '.join(systems)}")
    lines.append("")

    # Descriptive table for the primary metric.
    lines.append(
        f"## Ranking by {PRIMARY_METRIC} {_arrow(PRIMARY_METRIC)} (mean ± 95% CI)"
    )
    lines.append("")
    lines.append("| Rank | System | n | mean | 95% CI | std |")
    lines.append("|---|---|---|---|---|---|")
    ranked = sorted(
        (s for s in systems if PRIMARY_METRIC in desc[s]),
        key=lambda s: desc[s][PRIMARY_METRIC]["mean"],
        reverse=(METRIC_DIRECTION[PRIMARY_METRIC] == "higher"),
    )
    for i, s in enumerate(ranked, 1):
        d = desc[s][PRIMARY_METRIC]
        lines.append(
            f"| {i} | {s} | {d['n']} | {d['mean']:.4f} | "
            f"[{d['ci95_low']:.4f}, {d['ci95_high']:.4f}] | {d['std']:.4f} |"
        )
    lines.append("")

    # Full descriptive table (mean ± CI margin) across every metric.
    lines.append("## Descriptive statistics (mean ± 95% CI margin)")
    lines.append("")
    metrics = list(METRIC_DIRECTION)
    header = "| System | " + " | ".join(f"{m} {_arrow(m)}" for m in metrics) + " |"
    lines.append(header)
    lines.append("|" + "---|" * (len(metrics) + 1))
    for s in systems:
        cells = []
        for m in metrics:
            if m in desc[s]:
                d = desc[s][m]
                cells.append(f"{d['mean']:.3f} ± {d['ci95_margin']:.3f}")
            else:
                cells.append("—")
        lines.append(f"| {s} | " + " | ".join(cells) + " |")
    lines.append("")

    # Pairwise significance on the primary metric.
    lines.append(
        f"## Pairwise significance on {PRIMARY_METRIC} (paired, Holm-corrected)"
    )
    lines.append("")
    lines.append(
        "Wilcoxon signed-rank on the documents both systems processed. "
        f"`sig` = Holm-adjusted p < {ALPHA}."
    )
    lines.append("")
    lines.append(
        "| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |"
    )
    lines.append("|---|---|---|---|---|---|---|---|---|")
    for key, comp in pairwise[PRIMARY_METRIC].items():
        lines.append(
            f"| {comp['system_a']} | {comp['system_b']} | {comp['n_pairs']} | "
            f"{comp['mean_diff']:+.4f} | {comp['cohen_dz']:+.3f} | "
            f"{fmt_p(comp['t_pvalue_holm'])} | {fmt_p(comp['wilcoxon_pvalue_holm'])} | "
            f"{'yes' if comp['significant'] else 'no'} | {comp['better']} |"
        )
    lines.append("")
    lines.append(
        "_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. "
        "A significant p with a tiny dz means a reliable but small difference._"
    )
    lines.append("")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--results-dir",
        default=os.path.join(os.path.dirname(__file__), "results", "stdlib"),
        help="Directory with the *_eval.json per-document result files "
        "(default: the stdlib basis; the ablations/ subdir is not scanned).",
    )
    parser.add_argument(
        "--out-dir",
        default=os.path.join(os.path.dirname(__file__), "statistics"),
        help="Directory to write the descriptive/pairwise JSON and reports.",
    )
    parser.add_argument(
        "--metric-set",
        choices=["lexical", "structure"],
        default="lexical",
        help="'lexical' = the evaluation_script.py metrics (default); "
        "'structure' = the structure_eval.py metrics (per-document null values, "
        "i.e. undefined tau/accuracy, are skipped pairwise).",
    )
    args = parser.parse_args()

    global METRIC_DIRECTION, PRIMARY_METRIC
    if args.metric_set == "structure":
        METRIC_DIRECTION = STRUCTURE_METRIC_DIRECTION
        PRIMARY_METRIC = STRUCTURE_PRIMARY_METRIC

    os.makedirs(args.out_dir, exist_ok=True)
    datasets = load_results(args.results_dir)
    if not datasets:
        raise SystemExit(f"No per-document result files found in {args.results_dir}")

    for dataset, systems in sorted(datasets.items()):
        desc = descriptive_stats(systems)
        pairwise = pairwise_stats(systems)

        desc_path = os.path.join(args.out_dir, f"{dataset}_descriptive.json")
        pair_path = os.path.join(args.out_dir, f"{dataset}_pairwise.json")
        report_path = os.path.join(args.out_dir, f"{dataset}_report.md")

        with open(desc_path, "w", encoding="utf-8") as f:
            json.dump(desc, f, indent=2)
        with open(pair_path, "w", encoding="utf-8") as f:
            json.dump(pairwise, f, indent=2)
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(build_report(dataset, desc, pairwise))

        print(
            f"[{dataset}] {len(systems)} systems -> "
            f"{os.path.relpath(desc_path)}, {os.path.relpath(pair_path)}, "
            f"{os.path.relpath(report_path)}"
        )


if __name__ == "__main__":
    main()
