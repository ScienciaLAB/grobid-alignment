# Fulltext evaluation results

Six systems on two PubMed Central corpora, scored against the JATS reference
body text. This page is the canonical results page; the numbers come from
`evaluation/pmc/results/projfix/` (per-document JSONs) and the significance
reports in `evaluation/pmc/statistics/projfix/`. How they are produced is in
[`evaluation/pmc/readme.md`](../../evaluation/pmc/readme.md).

| | Bioinformatics (LS) | Materials Science (MS) |
|---|---|---|
| documents | 1,943 PDFs, **1,926 scored** (17 excluded, see below) | 2,595 |
| pages | 22,445 (11.6 / doc) | 41,642 (16.0 / doc) |
| source | PMC open-access, life-science and medical journals | PMC open-access, materials / physics / chemistry |

Systems: **GROBID** (0.9.2-SNAPSHOT, build `0.9.1-25-g460a4d522`, DL
configuration, CPU), **GROBID+PP** (the same build with PP-DocLayout-L
typed areas), **Docling**, **dots.ocr**, **olmOCR** and **MinerU 2.5**
(GPU, via modal.com; MinerU's inline LaTeX is rendered to Unicode before
scoring, as the reference's `<tex-math>` is).

## Body text

Normalised similarity (NS, rapidfuzz Levenshtein ratio on the normalised body
text), word and character error rate. Means over documents; LS on the 1,926
decontaminated documents.

| System | LS NS ↑ | LS WER ↓ | LS CER ↓ | MS NS ↑ | MS WER ↓ | MS CER ↓ |
|---|---|---|---|---|---|---|
| GROBID | 0.910 | 0.136 | 0.100 | 0.927 | 0.121 | 0.075 |
| **GROBID+PP** | **0.935** | **0.100** | **0.069** | **0.939** | **0.105** | **0.061** |
| Docling | 0.903 | 0.143 | 0.102 | 0.771 | 0.371 | 0.320 |
| dots.ocr | 0.910 | 0.111 | 0.101 | **0.950** | **0.059** | **0.057** |
| olmOCR | 0.899 | 0.125 | 0.118 | 0.926 | 0.086 | 0.080 |
| MinerU | **0.942** | **0.099** | **0.066** | 0.869 | 0.200 | 0.165 |

Ranking by NS: LS MinerU > GROBID+PP > dots.ocr ≈ GROBID > Docling > olmOCR;
MS dots.ocr > GROBID+PP > GROBID ≈ olmOCR > MinerU > Docling. Every pairwise
difference is significant at Holm-adjusted p < 0.05 (paired Wilcoxon over
the common documents; effect sizes and confidence intervals in the
[lexical reports](../../evaluation/pmc/statistics/projfix/lexical/)).
GROBID+PP over GROBID: +0.025 NS on LS (d_z 0.48, 65% of documents improve)
and +0.012 on MS (d_z 0.40, 56%).

## Structure

Section F1 (matched section titles), section order (Kendall τ over matched
sections), paragraph-to-section assignment accuracy, paragraph precision and
recall (matched paragraphs over predicted / reference paragraphs).

| System | corpus | Sec F1 ↑ | Sec τ ↑ | P→S ↑ | Para P ↑ | Para R ↑ |
|---|---|---|---|---|---|---|
| GROBID | LS | 0.860 | 0.987 | 0.960 | 0.850 | 0.885 |
| **GROBID+PP** | LS | 0.872 | 0.987 | 0.970 | **0.885** | 0.903 |
| Docling | LS | 0.838 | 0.988 | 0.977 | 0.685 | 0.932 |
| dots.ocr | LS | **0.896** | 0.934 | 0.983 | 0.658 | 0.959 |
| olmOCR | LS | 0.814 | **0.993** | 0.970 | 0.805 | 0.935 |
| MinerU | LS | 0.863 | 0.987 | **0.988** | 0.849 | **0.970** |
| GROBID | MS | 0.869 | 0.984 | 0.971 | 0.875 | 0.831 |
| **GROBID+PP** | MS | **0.881** | 0.984 | 0.980 | **0.901** | 0.917 |
| Docling | MS | 0.684 | **0.999** | 0.987 | 0.633 | 0.874 |
| dots.ocr | MS | 0.799 | 0.996 | 0.990 | 0.760 | **0.972** |
| olmOCR | MS | 0.705 | 0.999 | 0.959 | 0.879 | 0.939 |
| MinerU | MS | 0.722 | 0.999 | **0.992** | 0.797 | 0.885 |

GROBID+PP has the best section F1 and paragraph precision on MS and the best
paragraph precision on LS; the GPU systems trade paragraph precision for
recall (they split paragraphs more). The largest single effect of the
extension is MS paragraph recall, 0.831 → 0.917 (d_z 1.08), which the
[ablation](../component-ablation.md) attributes entirely to masking.
Structural significance reports: [`statistics/projfix/structure/`](../../evaluation/pmc/statistics/projfix/structure/).

## Figures and tables

Only the two TEI-producing systems are scored here. Figures are matched to
the JATS `<fig>` elements by caption similarity (threshold 0.70; precision over
all emitted figures); tables to `<table-wrap>` by label, then caption.

| | LS figures P / R / F1 | MS figures P / R / F1 | LS tables P / R / F1 | MS tables P / R / F1 |
|---|---|---|---|---|
| GROBID | 0.711 / 0.726 / 0.718 | 0.799 / 0.927 / 0.858 | **0.953** / 0.728 / **0.826** | **0.849** / 0.852 / **0.851** |
| **GROBID+PP** | 0.709 / **0.855** / **0.775** | **0.813** / **0.971** / **0.885** | 0.726 / **0.845** / 0.781 | 0.745 / **0.979** / 0.846 |

Routing raises figure recall and F1 on both corpora and table recall by 12 and
13 points, but GROBID+PP emits 4,441 and 5,406 table elements against 2,912
and 4,122 for plain GROBID (typed regions and GROBID's native tables are both
kept, unlike figures, which are reconciled), so table precision drops and
table F1 is lower on LS and level on MS. Deduplicating the typed and native
tables is the open item here.

Gold: 7,025 / 19,415 figures and 3,812 / 4,111 tables (LS / MS). Per-document
JSONs: `results/projfix/ablation/{LS,MS}_{none,grouped}_figcap.json` and
`results/projfix/tables/`. On the external OmniDocBench academic subset the
same mechanism lifts TableTEDS from 31.5 to 54.7
([OmniDocBench](../../evaluation/omnidocbench/readme.md)); on the table
extraction benchmark, GriTS-Top rises from 0.27 to 0.78 on BRGM
([table extraction](../../evaluation/tableExtraction/README.md)).

## Cost

Measured, not estimated. CPU rows: wall time on a 12-core Intel Xeon E5-2650 v4
without GPU at concurrency 10, priced at Modal's CPU + memory rate for 10 cores
and 16 GiB. GPU rows: total billed modal.com spend of the campaign divided by
documents, so they include container start-up and idle time. Details in
[`run-logs/cost_bench_grobid_full_2026-08-30.md`](../run-logs/cost_bench_grobid_full_2026-08-30.md).

| System | Hardware | Concurrency | s/doc LS / MS | $ per 1M docs LS | $ per 1M docs MS |
|---|---|---|---|---|---|
| GROBID | CPU, 10 cores / 16 GiB | 10 | 1.23 / 1.63 | 205 | 272 |
| **GROBID+PP** | CPU, 10 cores / 16 GiB | 10 | 5.8 / 8.1 | **968** | **1,345** |
| Docling | first available GPU | 4 / 16 | 7.6 / 7.0 | 3,090 | 3,645 |
| olmOCR | A100-40GB | 4 / 1 | 11.0 / 13.5 | 11,050 | 12,823 |
| dots.ocr | A100-40GB | 4 / 1 | 12.5 / 15.0 | 13,300 | 13,971 |
| MinerU | A100-40GB | 4 / 1 | 10.8 / 13.8 | 33,600 (50-document sample, both corpora) |

The detector is 80% of GROBID+PP's cost (4.73 / 6.49 s/doc of 5.8 / 8.1);
with typed areas the GROBID stage itself is slightly faster than plain GROBID
(1.09 / 1.59 s/doc) because the withheld tokens never reach the fulltext
model. Docling on the same CPU costs 7 to 11 times more than GROBID+PP.

## Related analyses

- [Component ablation](../component-ablation.md): masking produces the body-text gain, routing keeps the figures and tables.
- [Detector size](../detector-size.md): PP-DocLayout-M and -S are 5x and 13x faster than L but keep under half of the gain; the same page breaks every system down by the visual density of the document.
- [Oracle masks](../layout-detection/oracle-mask-endtoend.md): with ground-truth boxes instead of the detector the gain moves by +0.0007 NS, so the detector is not the bottleneck.
- [Data contamination](../data-contamination.md): the 17 excluded LS documents.

## Protocol

- **Reference**: the JATS body (`<body>`), sections and paragraphs kept with
  their nesting, notes and appendices included, front matter, references and
  the back matter's boilerplate excluded; `<tex-math>` rendered to Unicode.
  `evaluation/pmc/output-processing/extract_txt.py`.
- **Projection**: every system is projected to the same plain-text form by
  reference-free rules (`grobid_alignment_utils/projection.py`): GROBID and
  GROBID+PP from their TEI with one converter, the Markdown systems by
  dropping the front matter (up to the Introduction heading, or the leading
  non-body lines), the references and abstract sections. The rules and
  their validation are in [`projection_fix_2026-09-10.md`](../projection_fix_2026-09-10.md).
- **Lexical**: `evaluation_script.py --fast` (rapidfuzz). NS is
  `1 − normalised Levenshtein distance`; WER and CER from the same alignment.
  The stdlib `difflib` estimator used in July 2026 is flawed on long documents
  ([audit](../evaluation_audit.md)) and no longer used.
- **Structural**: `structure_eval.py`; the July header/paragraph reading-order
  metrics were replaced ([audit](../evaluation_audit.md), §2.5–2.6).
- **Figures / tables**: `figure_caption_evaluation.py`, `table_evaluation.py`.
- **Significance**: `compute_statistical_significance.py`, paired Wilcoxon
  and paired t on common documents, Holm correction within metric.
- **Exclusions**: the 17 LS documents found in GROBID's training PDF
  collection (`evaluation/pmc/statistics/projfix/bioinformatics_excluded_17.json`);
  documents a system failed on are excluded from that system's mean and
  listed in each JSON (`n_docs_failed`).

Superseded pages, kept for the record: [July 2026 stdlib numbers](history/results_2026-07_stdlib_emnlp.md)
and [August 2026 rapidfuzz recompute](history/reviewed_results_2026-08_rapidfuzz.md).
