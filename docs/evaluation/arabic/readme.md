# Arabic evaluation: GROBID and GROBID+PP, alone and with Indra OCR

How well does GROBID extract the text of Arabic papers, alone and with the figure and
table boxes of PP-DocLayout-L (GROBID+PP), and when Indra OCR reads the pages first.
GROBID alone does not work well on Arabic. With Indra first, NS goes from 0.202 to 0.578,
but sections and tables are still not found.

## Results

71 papers

| System | NS ↑ | WER ↓ | CER ↓ | Section F1 ↑ | Table F1 ↑ |
|---|---|---|---|---|---|
| GROBID | 0.202 | 0.999 | 0.946 | 0 | 0 |
| GROBID+PP | 0.133 | 0.991 | 0.889 | 0 | 0 |
| Indra → GROBID | **0.578** | **0.738** | 0.717 | 0.005 | 0 |
| Indra → GROBID+PP | 0.380 | 0.753 | **0.660** | 0.005 | 0 |

Many of these PDFs have a text layer that was broken on purpose. NS by quality of the
text layer, as mentioned in the dataset:

| Text layer | Papers | GROBID | GROBID+PP | Indra → GROBID | Indra → GROBID+PP |
|---|---|---|---|---|---|
| clean | 21 | 0.274 | 0.176 | 0.578 | 0.375 |
| ligatures in the wrong order | 10 | 0.279 | 0.161 | 0.583 | 0.385 |
| wrong letters | 8 | 0.281 | 0.181 | 0.592 | 0.419 |
| garbled | 14 | 0.199 | 0.147 | 0.581 | 0.364 |
| no usable text | 18 | 0.041 | 0.034 | 0.566 | 0.378 |

Without Indra the score is low even on the clean PDFs.

## What we found without OCR

- **Word order.** The words of an Arabic line come out from left to right, so in reverse
  order. Some words are also split.
- **Structure.** No section heading, paragraph or table matches the reference.
- **Boxes.** With the boxes, GROBID puts nearby paragraphs inside the figures and tables.
  About 18,500 Arabic words end up there, against 41 without the boxes, so they are
  missing from the body text.

## Indra first

The original text layer is thrown away and replaced by what Indra reads on the page:

PDF → page images → Indra → PDF with Indra's text → GROBID

**What improves**

- NS is higher on all 71 papers, and the words come out in the right order.
- The 6 scanned PDFs, which failed before, are now processed.

**What is still wrong**

- **Extra text in the body.** With Indra → GROBID, about 92% of the reference words are in
  the output, but it has 38,831 words against 24,235 in the reference. Much of the extra
  text is reference lists, abstracts and table cells.
- **Headings.** GROBID marks none of the 292 section headings as a heading.

### Commands

```bash
D=data/sources/synthetic_71_arabic
OCR=data/output_ocr/synthetic_71_arabic/indra_rtl
OUT=data/fulltext-evaluation/synthetic_71_arabic/output

# 1. PDF -> page images (300 dpi)
python evaluation/pmc/ocr/pdf_to_scanned_pdf.py $D/pdf $D/scanned_pdf

# 2. page images -> Indra -> PDF with Indra's text
python evaluation/pmc/ocr/run_indra.py $D/scanned_pdf $OCR --rtl

# 3a. GROBID
python evaluation/pmc/inference/run_grobid_tei.py $OCR $OUT/Grobid-Indra-rtl/raw --threads 4

# 3b. GROBID+PP
python evaluation/pmc/inference/run_grobid_typed_areas.py $OCR $OUT/paddle/masks-grouped \
  --url http://localhost:8070 -o $OUT/Grobid+PP-Indra-rtl/raw -w 4
```

## Method

**Only the body text is evaluated.** The ground truth of the dataset contains the full
page text. Our scripts score only the body of the GROBID output

| Kept | Left out |
|---|---|
| section headings, paragraphs | title, authors, affiliations, emails |
| | Arabic and English abstracts, keywords |
| | tables and their captions, footnotes |
| | page headers, page numbers, reference list |

**Direction marks removed.** GROBID puts invisible direction marks (U+202B, U+202C)
around Arabic words, which the scripts would count as errors. We remove them before
scoring. With the marks, NS is 0.171 for GROBID and 0.111 for GROBID+PP
(runs without OCR).
