"""
Compute corpus statistics from PMC JATS XML files.

Extracts: year, journal, publisher, language, domain/subject,
JATS keywords, and runs BERTopic + KeyBERT on abstracts.
"""

import argparse
import json
import logging
import os
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger(__name__)

# Data structures


@dataclass
class PaperMeta:
    """Metadata extracted from a single JATS XML file."""

    filename: str = ""
    pmc_id: str = ""
    doi: str = ""
    year: Optional[int] = None
    journal: str = ""
    publisher: str = ""
    language: str = ""  # from xml:lang
    detected_language: str = ""  # from langdetect if xml:lang missing
    article_type: str = ""
    subjects: list = field(default_factory=list)
    keywords: list = field(default_factory=list)
    abstract: str = ""


# XML Parsing


def _get_text(element) -> str:
    """Recursively extract all text from an element, stripping XML tags."""
    if element is None:
        return ""
    return "".join(element.itertext()).strip()


def _find_article(root: ET.Element) -> Optional[ET.Element]:
    """Find the <article> element, handling both root-level and wrapped formats."""
    if root.tag == "article":
        return root
    return root.find(".//article")


def parse_jats_xml(filepath: str) -> Optional[PaperMeta]:
    """Parse a single JATS XML file and return PaperMeta"""
    meta = PaperMeta(filename=os.path.basename(filepath))

    try:
        tree = ET.parse(filepath)
    except ET.ParseError as exc:
        log.warning("XML parse error in %s: %s", filepath, exc)
        return None

    root = tree.getroot()
    article = _find_article(root)

    #  article-type + language attributes
    if article is not None:
        meta.article_type = article.get("article-type", "")
        meta.language = article.get("{http://www.w3.org/XML/1998/namespace}lang", "")

    # journal-meta
    for jt in root.iter("journal-title"):
        meta.journal = _get_text(jt)
        break

    for pn in root.iter("publisher-name"):
        meta.publisher = _get_text(pn)
        break

    # article-meta
    article_meta = root.find(".//article-meta")
    if article_meta is None:
        article_meta = root.find(".//article/front/article-meta")

    if article_meta is not None:
        for aid in article_meta.findall("article-id"):
            id_type = aid.get("pub-id-type", "")
            if id_type == "pmc":
                meta.pmc_id = aid.text or ""
            elif id_type == "doi":
                meta.doi = aid.text or ""

        # Year
        best_year = None
        best_priority = 99
        priority_map = {"epub": 0, "ppub": 1, "collection": 2, "pmc-release": 3}
        for pub_date in article_meta.iter("pub-date"):
            yr_el = pub_date.find("year")
            if yr_el is not None and yr_el.text:
                try:
                    yr = int(yr_el.text)
                except ValueError:
                    continue
                pt = pub_date.get("pub-type", "")
                p = priority_map.get(pt, 10)
                if p < best_priority:
                    best_priority = p
                    best_year = yr
        meta.year = best_year

        # Subjects
        for subj in article_meta.iter("subject"):
            text = _get_text(subj)
            if text:
                meta.subjects.append(text)

        # Keywords
        for kwd in article_meta.iter("kwd"):
            text = _get_text(kwd)
            if text:
                meta.keywords.append(text)

        # Abstract
        abstract_el = article_meta.find(".//abstract")
        if abstract_el is not None:
            meta.abstract = _get_text(abstract_el)

    return meta


def parse_corpus(xml_dir: str) -> list[PaperMeta]:
    """Parse all XML/NXML files in a directory."""
    xml_dir = Path(xml_dir)
    files = sorted(
        p for p in xml_dir.iterdir() if p.suffix.lower() in (".xml", ".nxml")
    )
    log.info("Found %d XML files in %s", len(files), xml_dir)

    results = []
    errors = 0
    for i, fp in enumerate(files, 1):
        if i % 500 == 0:
            log.info("  Parsed %d / %d ...", i, len(files))
        meta = parse_jats_xml(str(fp))
        if meta is not None:
            results.append(meta)
        else:
            errors += 1

    log.info("Parsed %d files successfully (%d errors)", len(results), errors)
    return results


# Language detection


def detect_languages(papers: list[PaperMeta]):
    """Detect language from abstracts for papers missing xml:lang."""
    try:
        from langdetect import detect, LangDetectException
    except ImportError:
        log.warning(
            "langdetect not installed — skipping language detection. "
            "Install with: pip install langdetect"
        )
        return

    count = 0
    for p in papers:
        if not p.language and p.abstract and len(p.abstract) > 50:
            try:
                p.detected_language = detect(p.abstract)
                count += 1
            except LangDetectException:
                p.detected_language = "unknown"

    log.info("Detected language for %d papers missing xml:lang", count)


# Statistics computation


def compute_statistics(papers: list[PaperMeta]) -> dict:
    """Compute all statistics from parsed papers."""
    total = len(papers)
    stats = {"total_papers": total}

    # ---- Year distribution ----
    years = Counter(p.year for p in papers if p.year is not None)
    stats["year_distribution"] = dict(sorted(years.items()))

    # ---- Journal distribution ----
    journals = Counter(p.journal for p in papers if p.journal)
    stats["journal_distribution"] = {
        "unique_count": len(journals),
        "top_20": journals.most_common(20),
        "full": journals.most_common(),
    }

    # ---- Publisher distribution ----
    publishers = Counter(p.publisher for p in papers if p.publisher)
    stats["publisher_distribution"] = {
        "unique_count": len(publishers),
        "top_15": publishers.most_common(15),
        "full": publishers.most_common(),
    }

    # ---- Language (resolved: xml:lang + langdetect) ----
    resolved_langs = Counter()
    for p in papers:
        lang = p.language.lower().strip() if p.language else ""
        if not lang:
            lang = p.detected_language.lower().strip() if p.detected_language else ""
        if not lang:
            lang = "(unknown)"
        resolved_langs[lang] += 1
    stats["language_distribution"] = {
        "resolved": resolved_langs.most_common(),
        "from_xml_lang": Counter(
            p.language.lower() for p in papers if p.language
        ).most_common(),
        "from_langdetect": Counter(
            p.detected_language for p in papers if p.detected_language
        ).most_common(),
        "missing_count": sum(
            1 for p in papers if not p.language and not p.detected_language
        ),
    }

    # ---- Article type ----
    article_types = Counter(p.article_type for p in papers if p.article_type)
    stats["article_type_distribution"] = article_types.most_common()

    # ---- Subject / category from <subj-group> ----
    subjects = Counter()
    for p in papers:
        for s in p.subjects:
            subjects[s] += 1
    stats["subject_distribution"] = subjects.most_common(30)

    # ---- JATS Keywords ----
    keywords = Counter()
    papers_with_kw = 0
    for p in papers:
        if p.keywords:
            papers_with_kw += 1
            for kw in p.keywords:
                keywords[kw.lower()] += 1
    stats["jats_keywords"] = {
        "papers_with_keywords": papers_with_kw,
        "papers_without_keywords": total - papers_with_kw,
        "unique_count": len(keywords),
        "top_50": keywords.most_common(50),
    }

    # ---- Abstract coverage ----
    abstracts = [p.abstract for p in papers if p.abstract]
    stats["abstract_coverage"] = {
        "papers_with_abstract": len(abstracts),
        "papers_without_abstract": total - len(abstracts),
    }
    if abstracts:
        lengths = [len(a) for a in abstracts]
        lengths.sort()
        stats["abstract_coverage"]["length_stats"] = {
            "min": min(lengths),
            "max": max(lengths),
            "mean": sum(lengths) // len(lengths),
            "median": lengths[len(lengths) // 2],
        }

    return stats


# BERTopic


def run_bertopic(papers: list[PaperMeta], name: str, output_dir: Path) -> dict:
    """Run BERTopic on abstracts for unsupervised topic/domain discovery."""
    try:
        from bertopic import BERTopic
        from sentence_transformers import SentenceTransformer
    except ImportError:
        log.error(
            "BERTopic / sentence-transformers not installed. "
            "Install with: pip install bertopic sentence-transformers"
        )
        return {}

    docs = []
    doc_meta = []
    for p in papers:
        if p.abstract and len(p.abstract) > 100:
            docs.append(p.abstract)
            doc_meta.append(
                {"year": p.year, "journal": p.journal, "filename": p.filename}
            )

    log.info("Running BERTopic on %d abstracts for %s ...", len(docs), name)

    if len(docs) < 20:
        log.warning("Too few abstracts (%d) for meaningful topic modeling", len(docs))
        return {}

    embedding_model = SentenceTransformer("all-MiniLM-L6-v2")

    topic_model = BERTopic(
        embedding_model=embedding_model,
        nr_topics="auto",
        top_n_words=10,
        verbose=True,
        calculate_probabilities=False,
        min_topic_size=max(10, len(docs) // 100),
    )

    topics, _ = topic_model.fit_transform(docs)

    # Extract topic info
    topic_info = topic_model.get_topic_info()
    topic_info.to_csv(output_dir / f"{name}_bertopic_topics.csv", index=False)

    n_topics = len(topic_info[topic_info["Topic"] != -1])
    n_outliers = (
        int(topic_info[topic_info["Topic"] == -1]["Count"].sum())
        if -1 in topic_info["Topic"].values
        else 0
    )
    log.info("BERTopic found %d topics (%d outlier docs)", n_topics, n_outliers)

    # Build summary
    topic_summary = []
    for _, row in topic_info[topic_info["Topic"] != -1].head(20).iterrows():
        topic_words = topic_model.get_topic(row["Topic"])
        topic_summary.append(
            {
                "topic_id": int(row["Topic"]),
                "count": int(row["Count"]),
                "name": row.get("Name", ""),
                "top_words": [w for w, _ in topic_words[:10]] if topic_words else [],
            }
        )

    result = {
        "num_topics": n_topics,
        "num_outliers": n_outliers,
        "top_20_topics": topic_summary,
    }

    # Topics over time
    valid_years = [m["year"] for m in doc_meta if m["year"] is not None]
    if len(valid_years) > len(docs) * 0.8:
        try:
            timestamps = [str(m["year"]) if m["year"] else "unknown" for m in doc_meta]
            topics_over_time = topic_model.topics_over_time(
                docs, timestamps, nr_bins=15
            )
            topics_over_time.to_csv(
                output_dir / f"{name}_bertopic_topics_over_time.csv", index=False
            )
            log.info("Saved topics-over-time CSV")
        except Exception as exc:
            log.warning("Could not compute topics over time: %s", exc)

    return result


# KeyBERT


def run_keybert(papers: list[PaperMeta], name: str, output_dir: Path) -> dict:
    """Run KeyBERT on abstracts for keyword extraction."""
    try:
        from keybert import KeyBERT
    except ImportError:
        log.error("KeyBERT not installed. Install with: pip install keybert")
        return {}

    docs = [p.abstract for p in papers if p.abstract and len(p.abstract) > 100]
    log.info("Running KeyBERT on %d abstracts for %s ...", len(docs), name)

    if len(docs) < 10:
        log.warning("Too few abstracts for KeyBERT")
        return {}

    kw_model = KeyBERT("all-MiniLM-L6-v2")

    all_keywords = Counter()
    for i, doc in enumerate(docs):
        if i % 200 == 0:
            log.info("  KeyBERT progress: %d / %d ...", i, len(docs))
        try:
            kws = kw_model.extract_keywords(
                doc,
                keyphrase_ngram_range=(1, 2),
                stop_words="english",
                top_n=10,
                use_mmr=True,
                diversity=0.5,
            )
            for kw, score in kws:
                all_keywords[kw.lower()] += 1
        except Exception:
            continue

    keybert_top = all_keywords.most_common(100)

    # Compare with JATS keywords
    jats_kws = set()
    for p in papers:
        for kw in p.keywords:
            jats_kws.add(kw.lower())

    keybert_kws = set(kw for kw, _ in keybert_top)
    overlap = jats_kws & keybert_kws

    result = {
        "top_100_keywords": keybert_top,
        "comparison_with_jats": {
            "jats_unique": len(jats_kws),
            "keybert_top100_unique": len(keybert_kws),
            "overlap_count": len(overlap),
            "overlap_keywords": sorted(overlap)[:50],
        },
    }

    log.info(
        "KeyBERT done. Overlap with JATS: %d/%d shared",
        len(overlap),
        len(keybert_kws),
    )
    return result


# ---------------------------------------------------------------------------


def generate_report(stats: dict, name: str, output_dir: Path):
    """Generate a markdown summary report."""
    total = stats["total_papers"]
    lines = []
    lines.append(f"# Corpus Statistics Report: {name}\n")
    lines.append(f"**Total papers parsed**: {total}\n")

    # --- Year ---
    lines.append("## 1. Year Distribution\n")
    lines.append("| Year | Count | % |")
    lines.append("|------|------:|---:|")
    for yr, cnt in sorted(stats["year_distribution"].items()):
        lines.append(f"| {yr} | {cnt} | {100 * cnt / total:.1f}% |")
    lines.append("")

    # --- Journal ---
    jd = stats["journal_distribution"]
    lines.append(f"## 2. Journal Distribution ({jd['unique_count']} unique)\n")
    lines.append("| Rank | Journal | Count | % |")
    lines.append("|------|---------|------:|---:|")
    for i, (j, c) in enumerate(jd["top_20"], 1):
        lines.append(f"| {i} | {j} | {c} | {100 * c / total:.1f}% |")
    lines.append("")

    # --- Publisher ---
    pd = stats["publisher_distribution"]
    lines.append(f"## 3. Publisher Distribution ({pd['unique_count']} unique)\n")
    lines.append("| Rank | Publisher | Count | % |")
    lines.append("|------|----------|------:|---:|")
    for i, (p, c) in enumerate(pd["top_15"], 1):
        lines.append(f"| {i} | {p} | {c} | {100 * c / total:.1f}% |")
    lines.append("")

    # --- Language ---
    ld = stats["language_distribution"]
    lines.append("## 4. Language\n")
    lines.append("### Resolved (xml:lang + langdetect fallback)\n")
    lines.append("| Language | Count | % |")
    lines.append("|----------|------:|---:|")
    for lang, cnt in ld["resolved"]:
        lines.append(f"| {lang} | {cnt} | {100 * cnt / total:.1f}% |")
    lines.append("")

    # --- Article type ---
    lines.append("## 5. Article Type\n")
    lines.append("| Type | Count | % |")
    lines.append("|------|------:|---:|")
    for at, cnt in stats["article_type_distribution"]:
        lines.append(f"| {at} | {cnt} | {100 * cnt / total:.1f}% |")
    lines.append("")

    # --- Subject ---
    lines.append("## 6. Subject / Category (from JATS `<subj-group>`)\n")
    lines.append("| Subject | Count |")
    lines.append("|---------|------:|")
    for s, c in stats["subject_distribution"]:
        lines.append(f"| {s} | {c} |")
    lines.append("")

    # --- Keywords ---
    kw = stats["jats_keywords"]
    lines.append(
        f"## 7. JATS Author Keywords "
        f"({kw['papers_with_keywords']}/{total} papers, "
        f"{kw['unique_count']} unique)\n"
    )
    lines.append("| Rank | Keyword | Count |")
    lines.append("|------|---------|------:|")
    for i, (k, c) in enumerate(kw["top_50"], 1):
        lines.append(f"| {i} | {k} | {c} |")
    lines.append("")

    # --- Abstract coverage ---
    ac = stats["abstract_coverage"]
    lines.append("## 8. Abstract Coverage\n")
    lines.append(f"- Papers with abstract: **{ac['papers_with_abstract']}** / {total}")
    if "length_stats" in ac:
        ls = ac["length_stats"]
        lines.append(
            f"- Length (chars): min={ls['min']}, max={ls['max']}, "
            f"mean={ls['mean']}, median={ls['median']}"
        )
    lines.append("")

    # --- BERTopic ---
    if "bertopic" in stats:
        bt = stats["bertopic"]
        lines.append(
            f"## 9. BERTopic — Discovered Topics ({bt['num_topics']} topics)\n"
        )
        lines.append(f"Outlier documents: {bt['num_outliers']}\n")
        lines.append("| Topic ID | Count | Top Words |")
        lines.append("|----------|------:|-----------|")
        for t in bt["top_20_topics"]:
            words = ", ".join(t["top_words"][:8])
            lines.append(f"| {t['topic_id']} | {t['count']} | {words} |")
        lines.append("")

    # --- KeyBERT ---
    if "keybert" in stats:
        kb = stats["keybert"]
        lines.append("## 10. KeyBERT — Extracted Keywords (top 50)\n")
        lines.append("| Rank | Keyword | Doc Frequency |")
        lines.append("|------|---------|------:|")
        for i, (k, c) in enumerate(kb["top_100_keywords"][:50], 1):
            lines.append(f"| {i} | {k} | {c} |")
        lines.append("")

        comp = kb["comparison_with_jats"]
        lines.append("### KeyBERT vs JATS Keywords Overlap\n")
        lines.append(f"- JATS unique keywords: {comp['jats_unique']}")
        lines.append(f"- KeyBERT top-100 unique: {comp['keybert_top100_unique']}")
        lines.append(f"- Shared: **{comp['overlap_count']}**")
        if comp["overlap_keywords"]:
            lines.append(
                f"- Sample overlap: {', '.join(comp['overlap_keywords'][:20])}"
            )
        lines.append("")

    report_path = output_dir / f"{name}_report.md"
    report_path.write_text("\n".join(lines), encoding="utf-8")
    log.info("Saved report: %s", report_path)


# Main pipeline


def process_corpus(xml_dir: str, name: str, output_dir: Path):
    """Full pipeline for a single corpus."""
    log.info("=" * 60)
    log.info("Processing corpus: %s (%s)", name, xml_dir)
    log.info("=" * 60)

    # 1. Parse XMLs
    papers = parse_corpus(xml_dir)
    if not papers:
        log.error("No papers parsed — aborting")
        return

    # 2. Language detection for papers missing xml:lang
    detect_languages(papers)

    # 3. Compute statistics
    stats = compute_statistics(papers)

    # 4. BERTopic
    log.info("--- Running BERTopic ---")
    bt_result = run_bertopic(papers, name, output_dir)
    if bt_result:
        stats["bertopic"] = bt_result

    # 5. KeyBERT
    log.info("--- Running KeyBERT ---")
    kb_result = run_keybert(papers, name, output_dir)
    if kb_result:
        stats["keybert"] = kb_result

    # 6. Save raw stats JSON
    def _serialize(obj):
        if isinstance(obj, Counter):
            return dict(obj)
        raise TypeError(f"Not serializable: {type(obj)}")

    with open(output_dir / f"{name}_statistics.json", "w") as f:
        json.dump(stats, f, indent=2, ensure_ascii=False, default=_serialize)
    log.info("Saved statistics JSON")

    # 7. Generate markdown report
    generate_report(stats, name, output_dir)

    log.info(" Done processing %s — results in %s", name, output_dir)


def main():
    parser = argparse.ArgumentParser(
        description="Compute corpus statistics from PMC JATS XML files.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--xml-dir",
        nargs="+",
        required=True,
        help="Path(s) to XML directory/directories.",
    )
    parser.add_argument(
        "--name",
        nargs="+",
        default=None,
        help="Label(s) for each corpus. Must match --xml-dir count.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default="corpus_statistics_output",
        help="Output directory for results (default: corpus_statistics_output/)",
    )

    args = parser.parse_args()

    if args.name is None:
        args.name = [f"corpus_{i}" for i in range(len(args.xml_dir))]
    if len(args.name) != len(args.xml_dir):
        parser.error("--name count must match --xml-dir count")

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    for xml_dir, name in zip(args.xml_dir, args.name):
        process_corpus(xml_dir, name, output_dir)

    log.info("All done! Results saved to %s", output_dir)


if __name__ == "__main__":
    main()
