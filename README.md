# grobid-alignment

Can a CPU-only PDF parser match GPU vision-language parsers on scientific
articles? This project benchmarks [GROBID](https://github.com/kermitt2/grobid)
against Docling, dots.ocr, olmOCR and MinerU on two PubMed Central corpora, and
develops **GROBID+PP**: GROBID with a lightweight layout detector
(PP-DocLayout-L) in front of it, which masks figures, tables, headers and
footers out of the fulltext model and routes the figure and table regions to
GROBID's own figure and table models.

## Results at a glance

Two corpora of open-access PMC articles with JATS references:
**Bioinformatics** (LS, 1,943 documents, 1,926 after excluding the 17 that
overlap GROBID's training collection) and **Materials Science** (MS, 2,595).
All numbers below are on the final evaluation protocol
(`evaluation/pmc/results/projfix/`); full tables, metrics and significance
tests are in [docs/evaluation/readme.md](docs/evaluation/readme.md).

**Body text** (normalised similarity ↑ and word error rate ↓ against the JATS body):

| System | Hardware | LS NS | LS WER | MS NS | MS WER |
|---|---|---|---|---|---|
| GROBID | CPU | 0.910 | 0.136 | 0.927 | 0.121 |
| **GROBID+PP** (ours) | CPU | **0.935** | **0.100** | **0.939** | **0.105** |
| Docling | GPU | 0.903 | 0.143 | 0.771 | 0.371 |
| dots.ocr | GPU | 0.910 | 0.111 | **0.950** | **0.059** |
| olmOCR | GPU | 0.899 | 0.125 | 0.926 | 0.086 |
| MinerU | GPU | **0.942** | **0.099** | 0.869 | 0.200 |

GROBID+PP is second on both corpora, behind a different GPU system each time
(MinerU on LS, dots.ocr on MS), and every pairwise difference is significant
(paired Wilcoxon, Holm-corrected). It beats plain GROBID on every body-text and
structure metric on both corpora: +0.025 / +0.012 NS, and the largest structural gain is paragraph
recall on MS, 0.831 → 0.917.

**Figures and tables** (GROBID and GROBID+PP; caption-matched figures at 0.70,
JATS label-matched tables):

| | LS figure F1 | MS figure F1 | LS table F1 | MS table F1 |
|---|---|---|---|---|
| GROBID | 0.718 | 0.858 | **0.826** | **0.851** |
| **GROBID+PP** | **0.775** | **0.885** | 0.781 | 0.846 |

GROBID+PP finds more figures and tables (table recall 0.73 → 0.85 on LS,
0.85 → 0.98 on MS) but emits duplicated table regions, so table precision and
F1 fall on LS; figure F1 rises on both corpora.

**Cost** (measured; CPU rows at Modal's CPU rate on a 12-core Xeon E5-2650 v4
without GPU, GPU rows as billed on modal.com; s/doc is LS / MS):

| System | s/doc | $ per 1M documents (LS / MS) |
|---|---|---|
| GROBID | 1.2 / 1.6 | 205 / 272 |
| **GROBID+PP** | 5.8 / 8.1 | **968 / 1,345** |
| Docling | 7.6 / 7.0 | 3,090 / 3,645 |
| olmOCR | 11.0 / 13.5 | 11,050 / 12,823 |
| dots.ocr | 12.5 / 15.0 | 13,300 / 13,971 |
| MinerU | 10.8 / 13.8 | 33,600 (50-document sample) |

**What the extension's gain is made of** ([component ablation](docs/component-ablation.md)):
masking the figure and table regions out of the fulltext model produces the
whole body-text gain (LS +0.023 of +0.025 NS); routing them to the figure and
table models adds nothing to body text but is what keeps the figures and
tables: without it MS emits 17 tables instead of 5,406.

**Detector size** ([docs/detector-size.md](docs/detector-size.md)): the
smaller PP-DocLayout-M and -S detectors cut the pipeline to 2.0 / 2.8 and
1.4 / 2.0 s/doc, but keep less than half of the NS gain and lose 10 to 31
points of figure and table F1. L stays best on every metric.

**Where the gain lives**: the NS gain over plain GROBID grows monotonically
with the share of page area covered by figures and tables, from +0.012 to
+0.045 (LS) and +0.001 to +0.026 (MS) between the sparsest and densest
quarter of each corpus ([detector-size.md, visual density](docs/detector-size.md#ns-gain-by-visual-density)).

**Layout detectors on DocLayNet** ([docs/layout-detection/readme.md](docs/layout-detection/readme.md)):
PP-DocLayoutV3 has the best detection AP (0.591 at IoU 0.50) but PP-DocLayout-L
(0.455, 0.47 s/page on CPU) is the deployed choice on accuracy-to-latency; the
[oracle-mask analysis](docs/layout-detection/oracle-mask.md) shows detector
quality is not the bottleneck of the pipeline.

**Data contamination** ([docs/data-contamination.md](docs/data-contamination.md)):
no DOI overlap between the evaluation corpora and the olmOCR, DocLayNet or
M6Doc training sets; 17 Bioinformatics PDFs are in GROBID's training collection
(3 of them with annotations) and are excluded from every reported number.

## Documentation

### Results and analysis

- [Fulltext evaluation results](docs/evaluation/readme.md) — body text, structure, figures, tables and cost for all systems on both corpora, with the evaluation protocol and significance reports
- [Component ablation](docs/component-ablation.md) — masking vs. routing: which half of the mechanism produces the gain
- [Detector size and visual density](docs/detector-size.md) — PP-DocLayout-L / M / S behind GROBID+PP; NS gain by visual density; all systems by visual-information bin (same cuts on both corpora)
- [Results by visual density, paper version](docs/visual-density.md) — plain GROBID vs GROBID+PP and all six systems in six bins of figure/table area share, with confidence intervals and paired tests per bin; what the sparsest and densest documents are
- [Layout detection on DocLayNet](docs/layout-detection/readme.md) — per-category AP, throughput and confusion matrices for the PaddlePaddle detectors and LADaS
- [Oracle-mask analysis](docs/layout-detection/oracle-mask.md) and [end-to-end oracle mask](docs/layout-detection/oracle-mask-endtoend.md) — detector vs. ground-truth masks; is detector quality the bottleneck?
- [OmniDocBench, scientific-article subset](evaluation/omnidocbench/readme.md) — GROBID vs. GROBID+PP on an external benchmark (TableTEDS 31.5 → 54.7)
- [Table extraction benchmark](evaluation/tableExtraction/README.md) — GROBID+PP on ICDAR, BRGM, PubTables and Table-arXiv
- [Data contamination](docs/data-contamination.md) — DOI and MD5 overlap between the evaluation corpora and training sets
- [OCR evaluation on scanned PDFs](docs/evaluation/ocr/readme.md) — Tesseract and Indra OCR in front of GROBID and GROBID+PP, compared with the original PDFs
- [Arabic evaluation](docs/evaluation/arabic/readme.md) — GROBID and GROBID+PP on 71 synthetic Arabic papers, alone and with Indra OCR
- [Equations](docs/equations/readme.md) and [tables](docs/tables/readme.md) extraction examples
- Statistical significance reports: [`evaluation/pmc/statistics/projfix/`](evaluation/pmc/statistics/projfix/)

### Pipelines (how the numbers are produced)

- [PMC fulltext evaluation pipeline](evaluation/pmc/readme.md) — data, inference for every system, projection to text, lexical / structural / figure / table scoring, significance
- [Layout detection evaluation](evaluation/layout-evaluation/readme.md) — scoring the detectors on DocLayNet; [benchmark harness](evaluation/layout-evaluation/benchmark/README.md)
- [OlmOCR-Bench](evaluation/olmo-bench/readme.md) — benchmark dataset and URL extraction
- [lm-inference](https://github.com/ScienciaLAB/lm-inference) (submodule) — layout detection and caption merging locally; GPU systems via modal.com
- [grobid-alignment-data](https://huggingface.co/buckets/sciencialab/grobid-alignment-data) (Hugging Face bucket, synced to `data/`) — source PDFs and JATS, every system's raw output and projected text, detector outputs and masks

### Working notes (chronological)

- [Evaluation audit](docs/evaluation_audit.md) (2026-08-24) — why the stdlib estimator and the old structural metrics were dropped
- [Figure fix](docs/figure_fix_2026-08-25.md) and [review response](docs/review_response_2026-08-25.md) (2026-08-25) — caption-anchored masks and typed/native figure reconciliation
- [Cost benchmarks](docs/run-logs/cost_bench_grobid_full_2026-08-30.md) (2026-08-30) and [GROBID-full quality run](docs/run-logs/quality_grobid_full_2026-08-30.md)
- [Projection fix](docs/projection_fix_2026-09-10.md) (2026-09-10) — the final reference-free projection rules
- [Page breaks and the paragraph metrics](docs/page-break-paragraphs.md) (2026-11-01) — how much of the paragraph-precision lead is page-level output; large for Docling and dots.ocr, nil for MinerU, lead survives
- [Repository cleanup plan](docs/repo_cleanup_plan.md)
- Superseded results pages: [July 2026 stdlib numbers](docs/evaluation/history/results_2026-07_stdlib_emnlp.md), [August 2026 rapidfuzz recompute](docs/evaluation/history/reviewed_results_2026-08_rapidfuzz.md)

## Getting started

This repo uses a git submodule (`lm-inference/` for the detector and GPU
inference code):

```shell
git clone git@github.com:ScienciaLAB/grobid-alignment.git
cd grobid-alignment
git submodule update --init --recursive
```

The datasets and outputs live in the Hugging Face bucket
[`sciencialab/grobid-alignment-data`](https://huggingface.co/buckets/sciencialab/grobid-alignment-data),
which is synced to `data/` (about 23 GB):

```shell
pip install -U huggingface_hub
hf buckets sync hf://buckets/sciencialab/grobid-alignment-data ./data
```

`--include` restricts the sync to a part of the bucket, e.g.
`--include "sources/PMC_1943_lifescience/*"`.

Create a Python environment and install the dependencies:

```shell
python -m venv venv
source venv/bin/activate
pip install -e .
```

Extras: `.[corpus-stats]` adds the topic models used by
`evaluation/pmc/corpus_statistics` (pulls in torch), `.[test]` the pytest
stack, `.[dev]` the linting tools.

GROBID+PP needs a GROBID service built from the
[`feature/add-ignore-areas-api`](https://github.com/kermitt2/grobid/tree/feature/add-ignore-areas-api)
branch (the `typedAreas` request parameter) and the PaddleOCR environment
described in `lm-inference`. The [pipeline readme](evaluation/pmc/readme.md)
walks through every step.

## Contributing

The code is formatted with Ruff; configure your IDE accordingly
([instructions](https://docs.astral.sh/ruff/editors/setup/#vs-code)). A
pre-commit hook checks formatting before each commit:

```shell
pip install -e ".[dev]"
pre-commit install
```
