import json
import os
import numpy as np
import matplotlib.pyplot as plt
import argparse

METRICS = ["ned", "precision", "recall", "f1", "rouge_l", "reading_order", "coverage"]

METRIC_LABELS = [
    "NED",
    "Precision",
    "Recall",
    "F1",
    "ROUGE-L",
    "Reading Order",
    "Coverage",
]


def load_model_results(folder_path):
    results = {}
    for filename in os.listdir(folder_path):
        if not filename.endswith(".json"):
            continue
        model_name = os.path.splitext(filename)[0]
        json_path = os.path.join(folder_path, filename)
        with open(json_path, "r") as f:
            data = json.load(f)
        agg = data.get("aggregate", {})
        results[model_name] = [agg.get(metric, 0) for metric in METRICS]
    return results


def plot_radar_chart(model_results, output_path="metrics_radar.png"):
    labels = METRIC_LABELS
    num_vars = len(labels)
    angles = np.linspace(0, 2 * np.pi, num_vars, endpoint=False).tolist()
    angles += angles[:1]

    def close_data(data):
        return data + data[:1]

    plt.figure(figsize=(8, 8))
    ax = plt.subplot(111, polar=True)
    for model_name, values in model_results.items():
        ax.plot(angles, close_data(values), label=model_name)
        ax.fill(angles, close_data(values), alpha=0.1)
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(labels)
    ax.set_title("Model Evaluation Comparison", fontsize=16)
    plt.legend(loc="upper right", bbox_to_anchor=(1.3, 1.1))
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()
    return output_path


def plot_runtime_cost(models, runtime_hours, cost_usd, output_path="runtime_cost.png"):
    x = np.arange(len(models))
    width = 0.35
    plt.figure(figsize=(12, 6))
    plt.bar(x - width / 2, runtime_hours, width, label="Total Runtime (hrs)")
    plt.bar(x + width / 2, cost_usd, width, label="Total Cost (USD)")
    plt.xlabel("Model")
    plt.ylabel("Value")
    plt.title("Runtime and Cost Comparison Across Models")
    plt.xticks(x, models)
    plt.legend()
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()
    return output_path


def plot_cost_per_million(models, avg_cost_per_doc, output_path="cost_per_million.png"):
    # Cost per 1 million documents
    cost_per_million = [c * 1_000_000 for c in avg_cost_per_doc]
    x = np.arange(len(models))
    plt.figure(figsize=(12, 6))
    plt.bar(x, cost_per_million, color="orange")
    plt.xlabel("Model")
    plt.ylabel("Cost per 1 Million Documents (USD)")
    plt.title(" Cost per 1 Million Documents")
    plt.xticks(x, models)
    plt.tight_layout()
    plt.savefig(output_path, bbox_inches="tight")
    plt.close()
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Generate evaluation charts for OCR models"
    )
    parser.add_argument(
        "--input_folder",
        "-i",
        type=str,
        required=True,
        help="Path to the folder containing JSON results",
    )
    args = parser.parse_args()
    input_folder = args.input_folder

    results = load_model_results(input_folder)

    radar_file = plot_radar_chart(results)
    print(f"Radar chart saved at: {radar_file}")

    models = ["DotsOCR", "OlmoOCR", "Docling", "GROBID"]
    runtime_hours = [6.45, 5.56, 4.07, 0.53]
    cost_usd = [15, 14.32, 6, 0]

    runtime_file = plot_runtime_cost(models, runtime_hours, cost_usd)
    print(f"Runtime chart saved at: {runtime_file}")

    avg_cost_per_doc = [0.0077, 0.00737, 0.003, 0]
    cost_million_file = plot_cost_per_million(models, avg_cost_per_doc)
    print(f"Cost per million chart saved at: {cost_million_file}")
