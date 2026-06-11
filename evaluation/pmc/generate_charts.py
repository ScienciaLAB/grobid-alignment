import json
import os
import numpy as np
import matplotlib.pyplot as plt
import argparse

METRICS = [
    "normalized_similarity",
    "rouge_l",
    "header_re_order",
    "paragraph_re_order",
    "coverage",
    "wer",
    "cer",
]

METRIC_LABELS = [
    "Normalized Similarity",
    "ROUGE-L",
    "Reading Order\n(Header)",
    "Reading Order\n(Paragraph)",
    "Coverage",
    "WER",
    "CER",
]

# Data
PMC_BIO_DATA = {
    "Docling": [
        0.7942,
        0.9105,
        0.4241,
        0.6264,
        0.8087,
        0.1995,
        0.3465,
    ],
    "olmOCR": [
        0.7806,
        0.8906,
        0.1747,
        0.4427,
        0.8275,
        0.2747,
        0.4163,
    ],
    "dots.ocr": [
        0.7151,
        0.8656,
        0.2073,
        0.6401,
        0.7396,
        0.3418,
        0.4726,
    ],
    "Grobid": [
        0.8222,
        0.9306,
        0.4246,
        0.6846,
        0.8416,
        0.1847,
        0.3198,
    ],
    "Hybrid pipeline": [
        0.8300,
        0.9359,
        0.5755,
        0.6839,
        0.8471,
        0.1735,
        0.3039,
    ],
}

PMC_MAT_DATA = {
    "Docling": [
        0.6129,
        0.8272,
        0.4341,
        0.6383,
        0.6775,
        0.4379,
        0.7261,
    ],
    "olmOCR": [
        0.5657,
        0.7763,
        0.4101,
        0.5892,
        0.6595,
        0.5435,
        0.7987,
    ],
    "dots.ocr": [
        0.5406,
        0.7599,
        0.2231,
        0.5992,
        0.5618,
        0.5468,
        0.7398,
    ],
    "Grobid": [
        0.6615,
        0.8444,
        0.4414,
        0.6370,
        0.7344,
        0.4034,
        0.6562,
    ],
    "Hybrid pipeline": [
        0.6838,
        0.8574,
        0.6709,
        0.6288,
        0.7365,
        0.3590,
        0.6049,
    ],
}

#  Grobid-only comparison (v0.8.2 vs dev)

GROBID_BIO = {
    "Grobid v0.8.2": [
        0.8159,
        0.9282,
        0.4484,
        0.6725,
        0.8332,
        0.1898,
        0.3307,
    ],
    "Grobid dev": [
        0.8222,
        0.9306,
        0.4246,
        0.6846,
        0.8416,
        0.1847,
        0.3198,
    ],
}

GROBID_MAT = {
    "Grobid v0.8.2": [
        0.6653,
        0.8474,
        0.4436,
        0.6488,
        0.7377,
        0.3980,
        0.6521,
    ],
    "Grobid dev": [
        0.6615,
        0.8444,
        0.4414,
        0.6370,
        0.7344,
        0.4034,
        0.6562,
    ],
}

# Runtime / cost  (Bioinformatics | Material Science)
RUNTIME_DATA = {
    "dataset": ["PMC Bioinformatics", "PMC Material Science"],
    "models": ["dots.ocr", "olmOCR", "Docling", "Grobid"],
    # Total runtime in hours
    "runtime_bio": [6.75, 5.933, 4.117, 0.899],
    "runtime_mat": [10.786, 9.756, 5.017, 1.412],
    # Total cost USD
    "cost_bio": [25.84, 21.46, 6.00, 0.813],
    "cost_mat": [36.24, 33.27, 9.46, 1.299],
    # Avg cost per doc USD
    "avg_bio": [0.0133, 0.01105, 0.00309, 0.000419],
    "avg_mat": [0.01397, 0.01282, 0.00365, 0.000501],
}


COLORS = [
    "#1f77b4",
    "#ff7f0e",
    "#2ca02c",
    "#d62728",
    "#9467bd",
    "#8c564b",
    "#e377c2",
    "#7f7f7f",
    "#bcbd22",
    "#17becf",
]

BAR_COLORS = [
    "#a559aa",  # Purple
    "#59a89c",  # Teal
    "#f0c571",  # Gold
    "#e02b35",  # Red
    "#082a54",  # Dark Blue
]

OUTPUT_DPI = 300


def _radar(ax, angles, values, label, color, alpha=0.03):
    closed = values + values[:1]
    ax.plot(angles, closed, color=color, linewidth=2.3, label=label)
    ax.fill(angles, closed, color=color, alpha=alpha)


def radar_chart(data: dict, title: str, output_path: str):
    """Radar chart with WER/CER flipped so outward = better."""
    labels = METRIC_LABELS
    n = len(labels)
    angles = np.linspace(0, 2 * np.pi, n, endpoint=False).tolist()
    angles += angles[:1]

    fig, ax = plt.subplots(figsize=(13, 13), subplot_kw=dict(polar=True))

    for idx, (model, raw_values) in enumerate(data.items()):
        # Flip lower-is-better metrics (WER index=5, CER index=6)
        values = list(raw_values)
        for i in [5, 6]:
            values[i] = 1.0 - values[i]  # now higher = better
        color = BAR_COLORS[idx % len(BAR_COLORS)]
        _radar(ax, angles, values, model, color)

    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels, size=24)
    ax.tick_params(axis="x", pad=28)
    ax.set_ylim(0, 1)
    ax.set_yticks(np.linspace(0.2, 1.0, 5))
    ax.set_yticklabels([f"{v:.1f}" for v in np.linspace(0.2, 1.0, 5)], size=16)
    ax.grid(color="#b0b0b0", alpha=0.35, linewidth=0.8)
    ax.spines["polar"].set_color("#999999")
    ax.spines["polar"].set_alpha(0.6)
    ax.set_facecolor("#fafafa")

    for label, angle in zip(ax.get_xticklabels(), angles[:-1]):
        angle_deg = np.degrees(angle)
        label.set_rotation(angle_deg)
        label.set_rotation_mode("anchor")
        if 90 < angle_deg < 270:
            label.set_horizontalalignment("right")
        else:
            label.set_horizontalalignment("left")

    ax.set_title(title, size=28, pad=35)
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(1.15, 0.0),
        fontsize=16,
        frameon=False,
    )
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight", dpi=OUTPUT_DPI)
    plt.close()
    print(f"Saved: {output_path}")


#  BAR CHARTS


def plot_grouped_runtime(data: dict, output_path: str):
    models = data["models"]
    datasets = data["dataset"]
    runtimes = [data["runtime_bio"], data["runtime_mat"]]

    x = np.arange(len(models))
    width = 0.40
    fig, ax = plt.subplots(figsize=(14, 9))

    for i, (ds, rt) in enumerate(zip(datasets, runtimes)):
        bars = ax.bar(
            x + i * width - width / 2,
            rt,
            width,
            label=ds,
            color=BAR_COLORS[i % len(BAR_COLORS)],
            alpha=0.9,
        )
        ax.bar_label(bars, padding=2, fmt="%.2f", fontsize=22)

    ax.set_xlabel("Model", fontsize=28)
    ax.set_ylabel("Total Runtime (hours)", fontsize=28)
    ax.set_title("Total Runtime per Dataset", fontsize=32, pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=24)
    ax.tick_params(axis="y", labelsize=24)
    ax.legend(fontsize=20)
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight", dpi=OUTPUT_DPI)
    plt.close()
    print(f"Saved: {output_path}")


def plot_grouped_cost(data: dict, output_path: str):
    models = data["models"]
    datasets = data["dataset"]
    costs = [data["cost_bio"], data["cost_mat"]]

    x = np.arange(len(models))
    width = 0.40
    fig, ax = plt.subplots(figsize=(14, 9))

    for i, (ds, cost) in enumerate(zip(datasets, costs)):
        bars = ax.bar(
            x + i * width - width / 2,
            cost,
            width,
            label=ds,
            color=BAR_COLORS[i % len(BAR_COLORS)],
            alpha=0.9,
        )
        ax.bar_label(bars, padding=2, fmt="$%.2f", fontsize=22)

    ax.set_xlabel("Model", fontsize=28)
    ax.set_ylabel("Total Cost (USD)", fontsize=28)
    ax.set_title("Total Cost per Dataset", fontsize=32, pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=24)
    ax.tick_params(axis="y", labelsize=24)
    ax.legend(fontsize=20)
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight", dpi=OUTPUT_DPI)
    plt.close()
    print(f"Saved: {output_path}")


def plot_cost_per_million(data: dict, output_path: str):
    models = data["models"]
    datasets = data["dataset"]
    avgs = [data["avg_bio"], data["avg_mat"]]

    x = np.arange(len(models))
    width = 0.40
    fig, ax = plt.subplots(figsize=(14, 9))

    for i, (ds, avg) in enumerate(zip(datasets, avgs)):
        per_million = [c * 1_000_000 for c in avg]
        bars = ax.bar(
            x + i * width - width / 2,
            per_million,
            width,
            label=ds,
            color=BAR_COLORS[i % len(BAR_COLORS)],
            alpha=0.9,
        )
        # annotate
        for bar, val in zip(bars, per_million):
            if val > 0:
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height() + 100,
                    f"${val:,.0f}",
                    ha="center",
                    va="bottom",
                    fontsize=22,
                )

    ax.set_xlabel("Model", fontsize=28)
    ax.set_ylabel("Cost per 1 Million Documents (USD)", fontsize=28)
    ax.set_title("Cost per 1 Million Documents — PMC Datasets", fontsize=32, pad=15)
    ax.set_xticks(x)
    ax.set_xticklabels(models, fontsize=24)
    ax.tick_params(axis="y", labelsize=24)
    ax.legend(fontsize=20)
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight", dpi=OUTPUT_DPI)
    plt.close()
    print(f"Saved: {output_path}")


def plot_metric_bars(data: dict, dataset_name: str, output_path: str):
    """Bar chart for every metric, grouped by model."""
    # Use only first 5 metrics (exclude WER/CER — separate chart)
    metric_indices = list(range(5))
    metric_names = [METRIC_LABELS[i].replace("\n", " ") for i in metric_indices]
    models = list(data.keys())
    n_models = len(models)
    n_metrics = len(metric_indices)

    x = np.arange(n_metrics)
    width = 0.9 / n_models

    fig, ax = plt.subplots(figsize=(22, 8))
    for i, (model, values) in enumerate(data.items()):
        vals = [values[j] for j in metric_indices]
        offset = (i - n_models / 2 + 0.5) * width
        bars = ax.bar(
            x + offset,
            vals,
            width,
            label=model,
            color=BAR_COLORS[i % len(BAR_COLORS)],
            alpha=0.9,
        )
        ax.bar_label(bars, padding=2, fmt="%.2f", fontsize=18)

    ax.set_xlabel("Metric", fontsize=28)
    ax.set_ylabel("Score", fontsize=28)
    ax.set_title(f"Metric Comparison — {dataset_name}", fontsize=32, pad=90)
    ax.set_xticks(x)
    ax.set_xticklabels(metric_names, rotation=20, ha="right", fontsize=24)
    ax.tick_params(axis="y", labelsize=24)
    ax.set_ylim(0, 1.1)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.legend(
        fontsize=20, ncol=n_models, loc="lower center", bbox_to_anchor=(0.5, 1.02)
    )
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight", dpi=OUTPUT_DPI)
    plt.close()
    print(f"Saved: {output_path}")


def plot_grobid_radar(bio_data: dict, mat_data: dict, out_bio: str, out_mat: str):
    """Radar charts for Grobid-only, one per dataset."""
    radar_chart(bio_data, "Grobid Versions — PMC Bioinformatics", out_bio)
    radar_chart(mat_data, "Grobid Versions — PMC Material Science", out_mat)


# load from JSON folder


def load_model_results(folder_path):
    results = {}
    for filename in os.listdir(folder_path):
        if not filename.endswith(".json"):
            continue
        model_name = os.path.splitext(filename)[0]
        with open(os.path.join(folder_path, filename)) as f:
            data = json.load(f)
        agg = data.get("aggregate", {})
        results[model_name] = [agg.get(m, 0) for m in METRICS]
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output_dir", "-o", default="images", help="Directory to save charts"
    )
    parser.add_argument(
        "--input_folder",
        "-i",
        default=None,
        help="(Optional) JSON results folder to override hardcoded data",
    )
    args = parser.parse_args()

    os.makedirs(args.output_dir, exist_ok=True)

    def out(name):
        return os.path.join(args.output_dir, name)

    #  Radar charts
    radar_chart(
        PMC_BIO_DATA, "PMC Bioinformatics — Model Comparison", out("radar_bio.png")
    )
    radar_chart(
        PMC_MAT_DATA, "PMC Material Science — Model Comparison", out("radar_mat.png")
    )

    #  Metric bar charts
    plot_metric_bars(PMC_BIO_DATA, "PMC Bioinformatics", out("metrics_bar_bio.png"))
    plot_metric_bars(PMC_MAT_DATA, "PMC Material Science", out("metrics_bar_mat.png"))

    #  Runtime / Cost charts (both datasets side by side)
    plot_grouped_runtime(RUNTIME_DATA, out("runtime_comparison.png"))
    plot_grouped_cost(RUNTIME_DATA, out("cost_comparison.png"))
    plot_cost_per_million(RUNTIME_DATA, out("cost_per_million.png"))

    # ── Grobid-only comparison charts

    plot_grobid_radar(
        GROBID_BIO,
        GROBID_MAT,
        out("grobid_radar_bio.png"),
        out("grobid_radar_mat.png"),
    )
