# Data Overlap & DOI-Based Contamination Analysis

## Goal

Our goal is to determine whether the evaluation dataset PMC_Sample_2025 (PubMed Central / PubNet) contains documents
that were also present in datasets used to train olmOCR, Docling, and DotsOCR. The analysis uses DOI extraction and
matching to detect potential data contamination.

## 📂 Datasets Overview

### 1. olmOCR-mix-0225

The dataset used to fine-tune olmOCR, publicly released as part of the olmOCR toolkit.

- Link: https://huggingface.co/datasets/allenai/olmOCR-mix-0225

#### Composition

- ~260,000 PDF pages
- > 100,000 unique documents
- 249,332 born-digital pages (web-crawled English PDFs, filtered for spam/forms)
- 16,803 scanned pages (Internet Archive; born-analog material)

#### Document Types

- Academic papers: 60%
- Brochures: 12%
- Legal documents: 11%
- Tables: 6%
- Diagrams: 5%

### 2. DocLayNet

Human-annotated dataset containing ~80,863 pages with layout annotations.

- Link: https://github.com/IBM/DocLayNet
- Source: CVPR 2022 — DocLayNet

#### Composition

- ~80,000 pages
- 11 layout classes: titles, tables, lists, text blocks, footnotes, figures, etc.

#### Provided assets:

- PNG page images
- single-page PDFs
- COCO layout annotations
- text-cell JSON

### 3. M6Doc

**Waiting for permissions**

Large multimodal document dataset used in Alibaba DAMO Academy’s M6 Document Understanding framework.

- Link: https://github.com/modelscope/modelscope/tree/master/modelscope/datasets/m6_doc

#### Composition

- Forms
- Receipts
- Business documents
- Financial reports
- Administrative documents

### 4. CDLA

**Not relevant as only contains Chinese documents**

Chinese Document Layout Analysis dataset; includes structured pages and text regions.

- Link: https://www.linuxfoundation.org/tools/cdla

#### Composition

- Scanned documents
- OCR ground-truth text
- Layout metadata
- multilingual scanned pages

## DOI Extraction Methodology

### PMC_Sample_2025

Extract DOIs from JATS xml files. Some documents missing DOIs.

- **DOI coverage note:** Some files are missing DOIs.
- **Number of files with NO DOI:** **36**

### Files with DOI extraction failure

| #   | File Name                                                                  |
|-----|----------------------------------------------------------------------------|
| 1   | J_Burns_Wounds_2007_Oct_5_7_e5_jobw07e5.nxml                               |
| 2   | Bull_Hist_Med_2008_82(3)\_646-671_bhm-82-3-646.nxml                         |
| 3   | J_RNAi_Gene_Silencing_2011_Jun_1_7_431-433_jrgs-07-431.nxml                |
| 4   | Eplasty_2011_May_3_11_e23_eplasty11e23.nxml                                |
| 5   | Theranostics_2011_May_10_1_277-289_thnov01p0277.nxml                       |
| 6   | AMIA_Summits_Transl_Sci_Proc_2010_Mar_1_2010_76-80_amia-s2010_cri_076.nxml |
| 7   | Curr_Oncol_2010_Feb_17(1)\_87-90_conc17-1-87.nxml                           |
| 8   | Summit_on_Translat_Bioinforma_2009_Mar_1_2009_90-94_amia-s2009-90.nxml     |
| 9   | J_Venom_Res_2011_Jun_8_2_17-23_JVR-02-017.nxml                             |
| 10  | J_Health_Popul_Nutr_2011_Feb_29(1)\_9-13_jhpn0029-0009.nxml                 |
| ... | ...                                                                        |

*(36 files total, see full CSV in `data/evaluation/DOIs_list/pmc_missing_dois.csv`)*

### olmOCR-mix-0225

#### Challenges

- Page-level dataset: PDFs are reconstructed from individual pages.
- No guarantee that all PDFs are scientific papers.
- There's no way to know if the article is scientific article.
- DOI extraction is only possible for pages with text content. (pages that already include the DOI)
  Approach

1. Group pages by PDF.
1. Concatenate text.
1. Extract DOIs.\
   => Out of 96,587 PDFs, 5,510 contain DOIs.

### DocLayNet

#### Challenges

- Page-level: not all pages from a PDF may be included.
- DOI may appear on omitted pages (e.g., title or first page).
- Some pages may only have images or incomplete text JSON, requiring OCR.\
  Approach

1. Filter scientific_articles.
1. Group pages by PDF.
1. Concatenate text.
1. Extract DOIs.
   Results
   Scientific pages in TRAIN split: 12230
   Unique scientific PDFs: 857
   Unique DOIs extracted: 235
   (Not all scientific documents contains DOIs)

### CDLA

CDLA (Chinese Document Layout Analysis) is primarily a Chinese-language dataset.
All documents are in Chinese, including text, titles, references, and other content.
The dataset provides page images and layout annotations (bounding boxes) for elements like text, title, figure, table, reference, equation, header, footer.
Because the dataset contains mostly Chinese content, the likelihood of finding English-style DOIs is very low.

### M6Doc

We require access.

## Contamination Matching

Normalize and compare DOIs across datasets:

- PMC vs olmOCR
- PMC vs DocLayNet
- PMC vs M6Doc / CDLA / others

### Per-Dataset DOI Overlap Table

This table summarizes overlaps between the PMC evaluation set and the training datasets.

| Training Dataset | Total DOIs | Overlapping DOIs with PMC | Status   |
|------------------|------------|---------------------------|----------|
| olmOCR_mix_0225  | 22,721     | 0                         | ✅ Clean  |
| DocLayNet        | 228        | 0                         | ✅ Clean  |
| M6Doc            | XX,XXX     | 0                         | ✅ Clean  |
| CDLA             | ------     | ---------                 | -------- |
