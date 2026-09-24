# Data Overlap & DOI-Based Contamination Analysis

## Result

| Training set of | Documents | Overlap with the evaluation corpora | Action |
|---|---|---|---|
| olmOCR (olmOCR-mix-0225) | 22,721 DOIs | 0 | none |
| Docling / layout (DocLayNet) | 228 DOIs | 0 | none |
| M6Doc | — | 0 | none |
| **GROBID** (grobid-training, 2,484 PDFs) | 9,706 annotated files | **19 PDFs by MD5** (17 Bioinformatics, 0 Materials, 2 in the small mixed samples); 5 carry annotations | **all 17 Bioinformatics documents excluded** from every reported number (n = 1,926 of 1,943); list in `evaluation/pmc/statistics/projfix/bioinformatics_excluded_17.json` |

The overlap with GROBID's own training collection is exact file reuse found by
MD5; DOI and title matching found no further case. Exposure is negligible from
the evaluation side (17 of 1,943 documents) but not for the smallest GROBID
models (`table`: 2 of 22 training documents), which is why the exclusion is
applied to the whole overlap rather than to the 5 annotated documents only.
Datasets, method and per-model exposure follow.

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
| grobid-training  | see below  | 19 documents (5 annotated) | ⚠️ Overlap — see [GROBID Training Data Overlap](#grobid-training-data-overlap-added-2026-08-30) |

> Note: the four datasets above are training data for the *baseline* systems. `grobid-training` is the
> training corpus of GROBID itself, the system under evaluation, and is analysed separately below.

---

## GROBID Training Data Overlap (added 2026-08-30)

Unlike olmOCR / DocLayNet / M6Doc / CDLA above — which are training sets for the *baseline* systems — this section
covers the training corpus of GROBID itself, i.e. the system under evaluation.

- Dataset: https://huggingface.co/datasets/sciencialab/grobid-training (gated; 2,484 PDFs)
- Annotations checked against: `grobid-trainer/resources/dataset` (9,706 TEI/XML files)
- Machine-readable exclusion list: `data/data_contamination/grobid_training_overlap.csv`

### Method

Three independent signals, run over all 2,484 training PDFs against every evaluation set:

1. **MD5** of every training PDF vs. every evaluation PDF.
2. **Article DOI** from JATS `article-meta` (4,512 evaluation DOIs) vs. DOIs on pages 1-2 of the training PDFs.
   Every hit was verified to be the article's own DOI, not a citation.
3. **Normalized title** substring match (punctuation- and hyphenation-insensitive).

DOI and title matching surfaced no document that MD5 had not already found, so the overlap is *exact file reuse*,
rather than the same article in a different rendition. The dataset manifest's own identifiers (the `doi` and
`biorxiv` sources, 403 derivable DOIs) yielded zero hits — the overlap sits entirely in the opaque
`original-collection` IDs, so a manifest-only check finds nothing.

Annotation status was then verified directly against the TEI files, not taken from the manifest flag:
filename matching (prefix and substring) plus tag-stripped content search on title and DOI. Positive control:
the five annotated documents were recovered (5/5 by DOI, 4/5 by title); the other fourteen returned zero hits
by every signal.

### Result: 19 overlapping documents

| Evaluation set | Size | Overlapping | In GROBID training data |
|----------------|------|-------------|-------------------------|
| PMC_1943_lifescience   | 1,943 | 17 | 3 |
| PMC_2595_chem_phy      | 2,595 | 0  | 0 |
| mixed_sample           | 10    | 0  | 0 |
| mixed_problematic_pdfs | 5     | 1  | 1 |
| mixed_multilang_sample | 5     | 1  | 1 |
| mixed_thesis           | 1     | 0  | 0 |

**5 of the 19 carry hand-annotated training data.** The remaining 14 are unannotated PDFs that sit in the
collection but feed no model — being in a PDF collection is not training.

#### Annotated — must be excluded

| Evaluation set | File | DOI | GROBID models |
|----------------|------|-----|---------------|
| PMC_1943_lifescience   | `J_Eval_Clin_Pract_2010_Dec_16(6)_1301-1308_jep0016-1301.pdf` | 10.1111/j.1365-2753.2009.01332.x | affiliation-address, fulltext, header, name-citation, name-header, reference-segmenter, segmentation, table |
| PMC_1943_lifescience   | `PLoS_Genet_2011_May_5_7(5)_e1002065_pgen.1002065.pdf`        | 10.1371/journal.pgen.1002065     | affiliation-address, fulltext, header, name-header, segmentation, table |
| PMC_1943_lifescience   | `Sex_Dev_2010_Sep_3_4(4-5)_213-224_sxd0004-0213.pdf`          | 10.1159/000314917                | name-header, reference-segmenter, segmentation |
| mixed_multilang_sample | `document.pdf`                                                | 10.1371/journal.pone.0037835     | header, segmentation |
| mixed_problematic_pdfs | `s41588-024-01785-9.pdf`                                      | 10.1038/s41588-024-01785-9       | segmentation |

#### Unannotated — in the PDF collection only, no model exposure

`Acc_Chem_Res_..._ar900286y`, `Addict_Biol_..._adb0016-0082`, `Am_J_Kidney_Dis_..._main`,
`Am_J_Obstet_Gynecol_..._main`, `Anaesthesia_..._anae0065-1153`, `Anal_Biochem_..._main`,
`Anim_Behav_..._main`, `Ann_Epidemiol_..._main`, `Ann_Gen_Hosp_Psychiatry_..._1475-2832-3-10`,
`Aphasiology_..._paph24-188`, `Appl_Radiat_Isot_..._main`, `Artif_Intell_..._main`,
`Auton_Neurosci_..._main`, `BMC_Endocr_Disord_..._1472-6823-11-11` (all PMC_1943_lifescience;
full filenames in the CSV).

### Per-model exposure

Denominators are distinct documents among the annotated `.tei.xml` files, counted from the TEI tree
(not from the dataset manifest, whose PDF counts are lower for several models).

| Model | Overlap | Docs in training data | Share |
|-------|---------|-----------------------|-------|
| table               | 2 | 22    | 9.09% |
| name-citation       | 1 | 15    | 6.67% |
| reference-segmenter | 2 | 128   | 1.56% |
| fulltext            | 2 | 207   | 0.97% |
| segmentation        | 5 | 944   | 0.53% |
| header              | 3 | 855   | 0.35% |
| name-header         | 3 | 1,134 | 0.26% |
| affiliation-address | 2 | 1,128 | 0.18% |
| figure, citation, date, shorttext, acknowledgment, funding-acknowledgement | 0 | — | clean |

### Decision

**Skip the 5 annotated documents in all reported evaluations.** Filter on
`data/data_contamination/grobid_training_overlap.csv` where `annotated == yes`.

Rationale for the asymmetry between the two framings, both of which should be stated in the paper:

- *From the evaluation side* the effect is negligible — 3/1,943 documents in PMC_1943_lifescience,
  0/2,595 in PMC_2595_chem_phy. Corpus-level scores do not move meaningfully.
- *From the training side* it is not negligible for the small models. `table` (22 documents) and
  `name-citation` (15) are tiny, so a single shared document is a meaningful fraction of what they saw.
  The full-text/structure evaluation leans on `segmentation`, `fulltext` and `header`, where exposure
  is 0.53%, 0.97% and 0.35%.

The 14 unannotated documents need no action.

### Notes and caveats

- `raw/` files under the TEI tree are unannotated feature dumps, not training data. `pgen.1002065` has a
  `reference-segmenter/corpus/raw` entry with no corresponding TEI, and is therefore correctly *not* counted
  as reference-segmenter training data.
- `evaluation/raw/` is a near-duplicate of `corpus/raw` (160 of 162 files shared, only 5 TEI), so it is not a
  held-out annotated split and appearances there carry no additional meaning.
- 5 of the 2,484 training PDFs yielded no extractable text and are covered by the MD5 signal only.
- MD5 cannot detect the same article present as a different file rendition; the DOI and title passes found no
  such case, but this remains the residual limitation.
