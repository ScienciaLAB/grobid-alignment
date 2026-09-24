> **Superseded.** These are the July 2026 (EMNLP submission) numbers, computed with the stdlib `difflib` estimator that [`../../evaluation_audit.md`](../../evaluation_audit.md) found flawed, on an earlier projection. Kept as the record of what was submitted. Current results: [`../readme.md`](../readme.md).

# Evaluation metrics

## Overview

This evaluation compares document parsing models across two PMC datasets: **Bioinformatics** (1,943 documents) and **Material Science** (2,595 documents).

**Models evaluated:**

- **dots.ocr** (A100-40GB)
- **olmOCR** (A100-40GB)
- **Docling** (A100-40GB)
- **MinerU** (MinerU2.5-2509, A100-40GB)
- **Grobid v0.8.2** (CPU)
- **Grobid dev v0.8.3-SNAPSHOT** (CPU)

## Performances and costs

### PMC (Bioinformatics)

| Model   | GPU       | Documents | Avg Runtime per Document | Total Runtime  | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|----------------|------------------|------------------------------|----------------------------------|
| dots.ocr | A100-40GB | 1943      | ~12s (estimated)         | 06:45:00       | $25.84           | $0.0133                      | $13,300                            |
| olmOCR  | A100-40GB | 1943      | ~11s (estimated)         | 05:56:00       | $21.46           | $0.01105                      | $11,050.00                            |
| Docling | A100-40GB | 1943      | 7.41s                    | 04:07:00       | $6               | $0.00309                      | $3,090.00                            |
| Grobid  | CPU(15 cores)      | 1943      | 1.64s                    | 0:53:57        | $0.813               | $0.000419                            | $419                                |

### PMC (Material science)

| Model   | GPU       | Documents | Avg Runtime per Document | Total Runtime | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|---------------|------------------|------------------------------|----------------------------------|
| dots.ocr | A100-40GB | 2595      | 14.96 seconds            | 10:47:11      | $36.24           | $0.01397                     | $13,971.10                       |
| olmOCR | A100-40GB | 2595      | 13.54 seconds            | 09:45:23      | $33.27           | $0.01282                     | $12,823.12                       |
| Docling | A100-40GB | 2595      | 6.96 seconds             | 05:01:00      | $9.46            | $0.00365                     | $3,645.47                        |
| Grobid  | CPU(15 cores)      | 2595      | 1.96 seconds             | 01:24:44      | $1.299                | $0.000501                            | $501                                |

### Small sample

| Model   | GPU       | Documents | Avg Runtime per Document | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|------------------|------------------------------|----------------------------------|
| dots.ocr | A100-40GB | 10        | 31.5s                    | 0.218562         | 0.021856                     | 21856                            |
| olmOCR | A100-40GB | 10        | 50s                      | 0.592682         | 0.059268                     | 59268                            |
| Docling | A100-40GB | 10        | 21s                      | 0.122770         | 0.012277                     | 12277                            |
| Grobid  | -         | 10        | 4.9s                     | N/A              | N/A                          |                                  |
| Qwen.   | A100-40GB | 10        | 292s (4:52)              | 1.583722         | 0.158372                     | 158372                           |

### Cost & Runtime Visualization

<div align="center">

| Runtime Comparison | Total Cost | Cost per 1 million documents |
|:------------------:|:----------:|:---------------:|
| ![Runtime](../images/runtime_comparison.png) | ![Cost](../images/cost_comparison.png) | ![Cost per Million](../images/cost_per_million.png) |

</div>

## Text extraction quality comparison

### PMC (Bioinformatics)

| System | normalized similarity ↑ | ROUGE-L ↑ | Reading Order Header Level ↑ | Reading Order paragraph Level ↑ | Coverage ↑ | word error rate ↓ | character error rate ↓ | Documents Evaluated | Documents Failed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Grobid dev + predetected zones: figure, table (caption merged, threshold) | 0.8300 | 0.9359 | 0.5755 | 0.6839 | 0.8471 | 0.1735 | 0.3039 | 1943 | 0 |
| Grobid dev | 0.8222 | 0.9306 | 0.4246 | 0.6846 | 0.8416 | 0.1847 | 0.3198 | 1943 | 0 |
| Grobid dev + predetected zones: figure, table | 0.8217 | 0.9297 | 0.5702 | 0.6817 | 0.8458 | 0.1873 | 0.3232 | 1943 | 0 |
| Grobid v0.8.2 | 0.8159 | 0.9282 | 0.4484 | 0.6725 | 0.8332 | 0.1898 | 0.3307 | 1943 | 0 |
| Docling | 0.7942 | 0.9105 | 0.4241 | 0.6264 | 0.8087 | 0.1995 | 0.3465 | 1943 | 0 |
| Grobid dev + predetected zones: figure, table, paratext | 0.7853 | 0.9247 | 0.569 | 0.6781 | 0.804 | 0.1951 | 0.3873 | 1943 | 0 |
| olmOCR | 0.7806 | 0.8906 | 0.1747 | 0.4427 | 0.8275 | 0.2747 | 0.4163 | 1942 | 1 |
| MinerU (LaTeX-normalized) | 0.7758 | 0.9145 | 0.2182 | 0.5943 | 0.8056 | 0.2299 | 0.4061 | 1936 | 4† |
| dots.ocr | 0.7151 | 0.8656 | 0.2073 | 0.6401 | 0.7396 | 0.3418 | 0.4726 | 1943 | 0 |
| MinerU | 0.6592 | 0.8881 | 0.2161 | 0.5831 | 0.7024 | 0.3594 | 0.6039 | 1935 | 5\* |

> \*MinerU (MinerU2.5-2509): all metrics are on the **same basis as the other rows** — stdlib `difflib.SequenceMatcher` with its default `autojunk` heuristic (normalized similarity is `.ratio()`, non-`--fast`; coverage/WER/CER are difflib). 5 docs timed out (>180 s) and 3 had no MinerU output → 1,935 of 1,943 evaluated. Its low similarity (0.66) is depressed by **two compounding effects**: (1) MinerU emits LaTeX/inline math (`$…$`) that bloats its text vs the plain-text ground truth, and (2) difflib's `autojunk` heuristic discards high-frequency characters (spaces, common letters) on long documents, which collapses the gestalt ratio for every long-doc row — MinerU's longer output is hit hardest. On the rapidfuzz Levenshtein basis (see `reviewed_results.md`), MinerU scores 0.83.

> †MinerU (LaTeX-normalized): same MinerU output and same stdlib basis, but the converter (`convert_mineru_output.py`) now maps inline LaTeX (`$…$`) to plain Unicode before scoring — e.g. `$5 0 \%$`→`50%`, `$\alpha _ { 2 }$`→`α2` — matching the plain-text ground-truth convention. This lifts similarity 0.66→**0.78**, coverage 0.70→0.81, and roughly halves WER/CER, moving MinerU from last to mid-pack (above the VLMs). The remaining gap to GROBID/Docling is genuine, no longer a markup artifact.

### PMC (Material science)

| System | normalized similarity ↑ | ROUGE-L ↑ | Reading Order Header Level ↑ | Reading Order paragraph Level ↑ | Coverage ↑ | word error rate ↓ | character error rate ↓ | Documents Evaluated | Documents Failed |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Grobid dev + predetected zones: figure, table (caption merged, threshold) | 0.6838 | 0.8574 | 0.6709 | 0.6288 | 0.7365 | 0.3590 | 0.6049 | 2595 | 0 |
| Grobid dev + predetected zones: figure, table (caption merged, distance) | 0.6836 | 0.8574 | 0.6705 | 0.6286 | 0.7357 | 0.3587 | 0.6048 | 2595 | 0 |
| Grobid v0.8.2 | 0.6653 | 0.8474 | 0.4436 | 0.6488 | 0.7377 | 0.398 | 0.6521 | 2595 | 0 |
| Grobid dev | 0.6615 | 0.8444 | 0.4414 | 0.637 | 0.7344 | 0.4034 | 0.6562 | 2595 | 0 |
| Docling | 0.6129 | 0.8272 | 0.4341 | 0.6383 | 0.6775 | 0.4379 | 0.7261 | 2595 | 0 |
| MinerU (LaTeX-normalized) | 0.6056 | 0.8395 | 0.2614 | 0.6007 | 0.6724 | 0.3895 | 0.7357 | 2582 | 12† |
| olmOCR | 0.5657 | 0.7763 | 0.4101 | 0.5892 | 0.6595 | 0.5435 | 0.7987 | 2595 | 0 |
| dots.ocr | 0.5406 | 0.7599 | 0.2231 | 0.5992 | 0.5618 | 0.5468 | 0.7398 | 2595 | 0 |
| MinerU | 0.4343 | 0.8113 | 0.2589 | 0.5909 | 0.5072 | 0.6027 | 0.9132 | 2582 | 12\*\* |
| Grobid dev + predetected zones: figure, table, paratext | TBC | TBC | TBC | TBC | TBC | TBC | TBC | TBC | TBC |
| Grobid dev + predetected zones: figure, table | TBC | TBC | TBC | TBC | TBC | TBC | TBC | TBC | TBC |

> \*\*MinerU (MinerU2.5-2509): same stdlib basis (`difflib.SequenceMatcher`, autojunk on) as the other rows; 12 docs timed out (>180 s) → 2,582 of 2,594 evaluated. Its similarity (0.43), coverage (0.51) and CER (0.91) are **not comparable** to the other systems here: MinerU's output format does not separate inline math from prose (formulas are emitted as inline `$…$` inside text blocks), so its plain text carries raw LaTeX that mismatches the plain-text ground truth, and difflib's autojunk heuristic then collapses the character-level match on these long, math-dense documents. That ROUGE-L stays high (0.81) while similarity craters (0.43) confirms the content is largely present — the gap is a rendering/format artifact, not missing text. On the rapidfuzz Levenshtein basis MinerU scores ≈ 0.72 here (see `reviewed_results.md`).

> †MinerU (LaTeX-normalized): same MinerU output and same stdlib basis, but the converter (`convert_mineru_output.py`) maps inline LaTeX (`$…$`) to plain Unicode before scoring (`$5 0 \%$`→`50%`, `$\alpha _ { 2 }$`→`α2`), matching the ground-truth convention. Similarity 0.43→**0.61**, coverage 0.51→0.67, WER/CER roughly halved — MinerU rises to mid-pack (above the VLMs, just below Docling). The residual gap to GROBID is genuine, not a markup artifact.

### Small sample

| System | normalized similarity ↑ | BLEU ↑ | ROUGE-L ↑ | Exact Match ↑ | Reading Order ↑ | Documents Evaluated |
|---|---|---|---|---|---|---|
| Docling | 0.7546 | 0.8273 | 0.9309 | 0.0 | 0.9989 | 10 |
| dots.ocr | 0.7231 | 0.7358 | 0.8490 | 0.0 | 0.9094 | 10 |
| Grobid | 0.7596 | 0.7957 | 0.8785 | 0.0 | 0.9893 | 10 |
| olmOCR | 0.7075 | 0.7820 | 0.8990 | 0.0 | 0.9989 | 10 |

### Quality Metrics Visualization

<div align="center">

#### PMC Bioinformatics

| Radar Chart | Metric Comparison |
|:-----------:|:-----------------:|
| ![Radar Bio](../images/radar_bio.png) | ![Metrics Bio](../images/metrics_bar_bio.png) |

#### PMC Material Science

| Radar Chart | Metric Comparison |
|:-----------:|:-----------------:|
| ![Radar Mat](../images/radar_mat.png) | ![Metrics Mat](../images/metrics_bar_mat.png) |

</div>

### Grobid Version Comparison (v0.8.2 vs dev)

#### Radar Comparison

<div align="center">

| PMC Bioinformatics | PMC Material Science |
|:------------------:|:--------------------:|
| ![Grobid Radar Bio](../images/grobid_radar_bio.png) | ![Grobid Radar Mat](../images/grobid_radar_mat.png) |

</div>
**Data Alignment and Naming Challenges:**

- During the evaluation phase, we encountered problems between the naming conventions of the predicted files (generated
  from PDFs) and the Ground Truth (XML) files. This resulted in an alignment challenge where corresponding files could
  not be automatically paired by standard filename matching.
- Format Inconsistencies: Variations in separators (. vs \_) and prefixes (PMC123 vs 123).
- Divergent IDs: Many PDFs used Publisher IDs (e.g: nanomaterials-05...) while XMLs used PMC IDs (e.g: 6027332), making
  automatic matching impossible without an external index.
- We implemented a normalization script to strip non-alphanumeric characters and prefixes, allowing us to align files
  with matching content strings.
- Successfully Mapped Evaluated: 443 unmatched: 2,181 (Due to divergent naming conventions)
