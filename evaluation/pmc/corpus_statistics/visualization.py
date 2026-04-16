import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import seaborn as sns
import numpy as np
import json
import argparse
from pathlib import Path

plt.style.use("seaborn-v0_8-whitegrid")


def generate_visualizations(stats_path: str, output_dir: str):
    """Generate visualizations from statistics JSON."""

    # Load stats
    with open(stats_path, "r") as f:
        stats = json.load(f)

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get corpus name from filename
    name = Path(stats_path).stem.replace("_statistics", "")
    total = stats.get("total_papers", 0)

    print(f"Generating visualizations for: {name}")
    print(f"Total papers: {total}")
    print(f"Output directory: {output_dir}")

    # 1. Year Distribution
    if stats.get("year_distribution"):
        fig, ax = plt.subplots(figsize=(12, 5))
        years = dict(sorted(stats["year_distribution"].items()))
        ax.bar(years.keys(), years.values(), color="steelblue", edgecolor="navy")
        ax.set_xlabel("Year", fontsize=12)
        ax.set_ylabel("Number of Papers", fontsize=12)
        ax.set_title(
            f"Publication Year Distribution ({name})", fontsize=14, fontweight="bold"
        )
        plt.xticks(rotation=45)
        plt.tight_layout()
        plt.savefig(output_dir / f"{name}_year_distribution.png", dpi=150)
        plt.close()
        print("  ✓ Year distribution")

    # 2. Journal Distribution
    if stats.get("journal_distribution"):
        jd = stats["journal_distribution"].get("top_20", [])
        if jd:
            fig, ax = plt.subplots(figsize=(12, 8))
            journals = [j[0][:50] for j in jd]
            counts = [int(j[1]) for j in jd]
            ax.barh(range(len(journals)), counts, color="steelblue", edgecolor="navy")
            ax.set_yticks(range(len(journals)))
            ax.set_yticklabels(journals)
            ax.invert_yaxis()
            ax.set_xlabel("Number of Papers", fontsize=12)
            ax.set_title(f"Top 20 Journals ({name})", fontsize=14, fontweight="bold")
            plt.tight_layout()
            plt.savefig(output_dir / f"{name}_journal_distribution.png", dpi=150)
            plt.close()
            print("  ✓ Journal distribution")

    # 3. Publisher Distribution
    if stats.get("publisher_distribution"):
        pd = stats["publisher_distribution"].get("top_15", [])
        if pd:
            fig, ax = plt.subplots(figsize=(10, 6))
            publishers = [p[0][:40] for p in pd]
            counts = [p[1] for p in pd]
            ax.barh(
                range(len(publishers)),
                counts,
                color=sns.color_palette("muted", len(publishers)),
            )
            ax.set_yticks(range(len(publishers)))
            ax.set_yticklabels(publishers)
            ax.invert_yaxis()
            ax.set_title(f"Top 15 Publishers ({name})", fontsize=14, fontweight="bold")
            plt.tight_layout()
            plt.savefig(output_dir / f"{name}_publisher_distribution.png", dpi=150)
            plt.close()
            print("  ✓ Publisher distribution")

    # 4. Language Distribution
    if stats.get("language_distribution"):
        ld = stats["language_distribution"].get("resolved", [])
        if ld:
            fig, ax = plt.subplots(figsize=(10, 6))
            langs = [lan[0] for lan in ld[:15]]
            counts = [lan[1] for lan in ld[:15]]
            ax.pie(
                counts,
                labels=langs,
                autopct="%1.1f%%",
                colors=sns.color_palette("Set2", len(langs)),
            )
            ax.set_title(
                f"Language Distribution ({name})", fontsize=14, fontweight="bold"
            )
            plt.tight_layout()
            plt.savefig(output_dir / f"{name}_language_distribution.png", dpi=150)
            plt.close()
            print("  ✓ Language distribution")

    # 5. Article Type Distribution
    if stats.get("article_type_distribution"):
        atd = stats["article_type_distribution"]
        if atd:
            fig, ax = plt.subplots(figsize=(10, 6))
            types = [a[0] for a in atd[:10]]
            counts = [a[1] for a in atd[:10]]
            ax.bar(
                range(len(types)), counts, color=sns.color_palette("pastel", len(types))
            )
            ax.set_xticks(range(len(types)))
            ax.set_xticklabels(types, rotation=45, ha="right")
            ax.set_title(
                f"Article Type Distribution ({name})", fontsize=14, fontweight="bold"
            )
            plt.tight_layout()
            plt.savefig(output_dir / f"{name}_article_type_distribution.png", dpi=150)
            plt.close()
            print("  ✓ Article type distribution")

    # 6. Subject Distribution
    if stats.get("subject_distribution"):
        sd = stats["subject_distribution"]
        if sd:
            fig, ax = plt.subplots(figsize=(12, 8))
            subjects = [s[0][:40] for s in sd[:20]]
            counts = [s[1] for s in sd[:20]]
            ax.barh(range(len(subjects)), counts, color="coral", edgecolor="darkred")
            ax.set_yticks(range(len(subjects)))
            ax.set_yticklabels(subjects)
            ax.invert_yaxis()
            ax.set_title(f"Top 20 Subjects ({name})", fontsize=14, fontweight="bold")
            plt.tight_layout()
            plt.savefig(output_dir / f"{name}_subject_distribution.png", dpi=150)
            plt.close()
            print("  ✓ Subject distribution")

    # 7. Keywords Distribution
    if stats.get("jats_keywords"):
        kw = stats["jats_keywords"].get("top_50", [])
        if kw:
            fig, ax = plt.subplots(figsize=(12, 10))
            keywords = [k[0] for k in kw[:30]]
            counts = [k[1] for k in kw[:30]]
            ax.barh(
                range(len(keywords)),
                counts,
                color=plt.cm.viridis(np.linspace(0, 0.8, len(keywords))),
            )
            ax.set_yticks(range(len(keywords)))
            ax.set_yticklabels(keywords)
            ax.invert_yaxis()
            ax.set_title(f"Top 30 Keywords ({name})", fontsize=14, fontweight="bold")
            plt.tight_layout()
            plt.savefig(output_dir / f"{name}_keywords_distribution.png", dpi=150)
            plt.close()
            print("  ✓ Keywords distribution")

    # 8 BERTopic Topics
    if stats.get("bertopic"):
        bt = stats["bertopic"]
        if bt.get("top_20_topics"):
            fig, ax = plt.subplots(figsize=(12, 8))
            topics_data = bt["top_20_topics"][:15]
            topics = [f"Topic {t['topic_id']}" for t in topics_data]
            counts = [t["count"] for t in topics_data]
            words = [", ".join(t["top_words"][:3]) for t in topics_data]

            ax.barh(
                range(len(topics)),
                counts,
                color=sns.color_palette("Spectral", len(topics)),
            )
            ax.set_yticks(range(len(topics)))
            ax.set_yticklabels(
                [f"{t}\n({w})" for t, w in zip(topics, words)], fontsize=8
            )
            ax.invert_yaxis()
            ax.set_title(
                f"BERTopic Topics ({bt['num_topics']} topics)",
                fontsize=14,
                fontweight="bold",
            )
            plt.tight_layout()
            plt.savefig(output_dir / f"{name}_bertopic_topics.png", dpi=150)
            plt.close()
            print("  ✓ BERTopic topics")

    print(f"Images saved to: {output_dir}")


def main():
    parser = argparse.ArgumentParser(
        description="Generate visualizations from statistics JSON"
    )
    parser.add_argument("--stats-json", required=True)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    generate_visualizations(args.stats_json, args.output_dir)


if __name__ == "__main__":
    main()
