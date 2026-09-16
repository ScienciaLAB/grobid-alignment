# OmniDocBench — scientific-article subset

GROBID and GROBID+PP scored on the part of OmniDocBench they are actually
defined over. Run 2026-09-02.

## Why a subset

The published benchmark cannot be run as-is:

- **v1.5 / v1.6 ship page images only.** The HuggingFace `main` branch has
  `images/` + `OmniDocBench.json` and no PDFs. GROBID has no OCR — it parses the
  pdfalto font stream — so the distributed benchmark is unparseable by it.
  Only the archived `v1_0` branch still carries `ori_pdfs/` (981 single-page
  slices of the source documents).
- **Most of the corpus is out of domain.** v1.5 is 1,651 pages: 13%
  (215) `academic_literature`, 54% (894) Chinese, and the rest slides,
  newspapers, exam papers, handwritten notes and textbooks.
- **It fails there, concretely.** On a stratified 90-page sample of
  `v1_0/ori_pdfs`, GROBID returned HTTP 500 on 15 and an empty body on 34.
  Weighted to the true source mix, **~44% of the 981 pages yield no body text**
  (handwritten notes 100%, PPT2PDF 80%, textbooks 70%).

So a whole-benchmark number would measure how much of OmniDocBench is an
English born-digital scientific article, not parser quality.

The subset is the intersection that is well defined for both sides: **v1.5
annotations for `academic_literature` pages that have a v1.0 source PDF**.

| | |
|---|---|
| pages | **129** (of the 215 v1.5 academic pages; the other 86 were added in v1.5 and have no PDF) |
| language | 129/129 English |
| text layer | 129/129 (median 3,829 chars) |
| provenance | 90 `docstructbench_*`, 39 `scihub_*` |
| GT content | 695 text blocks, 161 titles, 260 references, 94 figures, 79 tables, 48 display formulas |

**Standing caveat:** every file is a *single page* (`..._343.pdf`), while GROBID
is a document-level parser. On mid-article pages the TEI header comes back empty
— no title, no authors — because the header CRF has no document to grip. This
depresses both arms equally, but it means these numbers are not comparable to
GROBID's behaviour on whole articles.

## Pipeline

Both arms use the same GROBID build (`0.9.2-SNAPSHOT`, `0.9.1-25-g460a4d522`),
the same request payload and the same TEI→Markdown conversion, so the only
difference is the mask. Configuration matches `evaluation/pmc/run_bio_grouped_chain.sh`.

```shell
# 0. subset + PDFs
python evaluation/omnidocbench/build_subset.py -o <WORK>

# 1. plain GROBID
python evaluation/omnidocbench/run_grobid_plain.py \
    <WORK>/acad_pdf <WORK>/tei_plain http://localhost:8070 6

# 2. GROBID+PP: PP-DocLayout-L, raw box types, caption-anchored masks
(cd lm-inference && .venv-paddle/bin/python -m local.paddle_inference_batch \
    <WORK>/acad_pdf -o <WORK>/paddle_raw --model-name PP-DocLayout-L -w 4 --cleanup-images)
(cd lm-inference && python -m local.caption_merging \
    <WORK>/paddle_raw -o <WORK>/masks_grouped --strategy grouping)
python evaluation/pmc/inference/run_grobid_typed_areas.py \
    <WORK>/acad_pdf <WORK>/masks_grouped --url http://localhost:8070 -o <WORK>/tei_pp -w 6

# 3. TEI -> OmniDocBench markdown predictions
python evaluation/omnidocbench/tei2md.py <WORK>/tei_plain <WORK>/md_plain
python evaluation/omnidocbench/tei2md.py <WORK>/tei_pp    <WORK>/md_pp

# 4. score (OmniDocBench toolkit, py3.11 venv; teds_workers must be 1)
python pdf_validation.py --config configs/grobid_plain.yaml
python pdf_validation.py --config configs/grobid_pp.yaml
```

All stages: 129/129 success, 0 failures, both arms.
Detector cost 0.87 s/page on CPU (112 s total, 4 workers).

## Results

OmniDocBench v1.5 end-to-end metrics, `quick_match`, 129 pages, 79 GT tables.

| metric | | GROBID | GROBID+PP | Δ |
|---|---|---|---|---|
| TextEdit | ↓ | **0.116** | 0.128 | +0.012 |
| FormulaEdit | ↓ | **0.798** | 0.850 | +0.052 |
| TableEdit | ↓ | 0.581 | **0.319** | −0.262 |
| TableTEDS | ↑ | 31.47 | **54.75** | **+23.28** |
| TableTEDS-S | ↑ | 36.45 | **63.49** | **+27.04** |
| ReadOrderEdit | ↓ | 0.267 | **0.261** | −0.006 |

Structural output over the 129 pages:

| | GROBID | GROBID+PP | GT |
|---|---|---|---|
| tables emitted | 46 | **75** | 79 |
| …with row structure | 46 | 73 | — |
| table rows | 708 | 1,060 | — |
| figures emitted | 81 | 97 | 94 |
| formulas emitted | 36 | 32 | 48 |

### Reading the numbers

- **Tables are the headline.** TEDS 31.5 → 54.7 and structure-only 36.5 → 63.5,
  with tables emitted going 46 → 75 against 79 in the ground truth. This
  independently reproduces the table-structure claim of the paper (§tables,
  GriTS-Top 0.27 → 0.78 on Table-BRGM) on an external benchmark the project had
  not previously touched, and it is the routing half of the mechanism doing the
  work: the table model is unchanged, it is simply handed a bounded region.
- **TextEdit degrades slightly, and the metric explains why.** OmniDocBench's
  `text_block` metric filters `figure_caption`, `table_caption`, `*_footnote`,
  `header`, `footer`, `page_footnote`, `page_number` and `equation_caption` out
  of the ground truth (`src/dataset/end2end_dataset.py:2260`). Those are exactly
  the categories the masking suppresses, so the *benefit* of paratext masking is
  invisible to this metric by construction while its marginal cost still
  registers. This is a metric-design difference from the PMC protocol, not a
  contradiction of the +0.025/+0.012 NS gains reported there.
- **Formulas are a known floor.** GROBID emits the raw PDF text of an equation,
  not LaTeX, so display-formula edit distance is bad in both arms and gets no
  help from masking.

### No Overall score

The v1.5/v1.6 Overall is `((1 − TextEdit)·100 + TableTEDS + FormulaCDM) / 3`.
**FormulaCDM was not computed** — CDM needs Ghostscript, ImageMagick and a TeX
Live install, none of which are present on this machine. With CDM treated as 0
the floor is GROBID **40.0** and GROBID+PP **47.3**; each +10 CDM points adds
+3.3 to both.

Do not put these in the same column as the published leaderboard scores. Those
are the full 1,651-page v1.5; this is a 129-page single-page English academic
slice, and no reference system has been run on it yet. To make the comparison
legitimate, run Docling (and/or dots.ocr) over `acad_pdf/` through the same
`tei2md`-free markdown path and score with the same configs.

## Published scores, for the taxonomy table

- v1.5 leaderboard (the one matching the paper's olmOCR 81.79 / PP-StructureV3
  86.73): OmniDocBench README at commit `c6b7c8b30`.
  **dots.ocr = 88.41.** No Docling row; no MinerU 2.5 row (MinerU2-VLM 85.56).
- Docling has no v1.5 score — only v1.0, on the old inverted metric:
  Docling-2.14.0 OverallEdit **0.589** (lower better), below Marker.
- Current `main` is **v1.6_full**, not v1.5, and numbers moved: olmOCR
  81.79→85.74, GLM-OCR 94.62→95.22, FireRed-OCR 92.94→93.26, dots.ocr
  88.41→90.77, MinerU-2.5 93.04. Do not mix versions in one column.
- The paper attributes 90.67 to MinerU 2.5; OmniDocBench's own v1.5 table gives
  exactly 90.67 to **OpenDoc-0.1B**. Worth re-checking that citation.
