# Tesseract on scanned PDFs

GROBID cannot read a scanned PDF: there is no text in it. Here we test the
fallback: OCR the scan with Tesseract, then send the result to GROBID. Run on
both PMC corpora (1,943 life science, 2,595 chem/phys), with and without the
paddle boxes, and scored with the same scripts as the published results.

## Steps

1. **Scan** every PDF: pages rendered at 300 dpi, in colour, with no noise
   (`pdf_to_scanned_pdf.py`). These are clean scans, not real ones.
1. **OCR** each scan with Tesseract 5.5.1, default settings (`run_tesseract.py`).
   It writes a PDF: the page image plus invisible text.
1. **GROBID** on that PDF, alone and with the paddle boxes (`masks-grouped`,
   reused from the bucket).
1. **Score** with the published scripts (see `evaluation/pmc/readme.md`).

```shell
python evaluation/pmc/ocr/pdf_to_scanned_pdf.py data/sources/<corpus>/pdf data/sources/scanned/<corpus>/pdf
python evaluation/pmc/ocr/run_tesseract.py data/sources/scanned/<corpus>/pdf data/sources/scanned/<corpus>/ocr_tesseract
```

## Results

Original PDF (published) → Tesseract scan. No document failed.

| | Text (NS) | Headings (F1) | Figures (F1) | Tables (F1) |
|---|---|---|---|---|
| Life science, GROBID | 0.910 → 0.849 | 0.860 → 0.730 | 0.718 → 0.505 | 0.826 → 0.790 |
| Life science, GROBID+PP | 0.935 → 0.895 | 0.872 → 0.745 | 0.775 → 0.635 | 0.781 → 0.805 |
| Chem/phys, GROBID | 0.927 → 0.870 | 0.869 → 0.773 | 0.858 → 0.710 | 0.851 → 0.885 |
| Chem/phys, GROBID+PP | 0.939 → 0.910 | 0.881 → 0.795 | 0.885 → 0.799 | 0.846 → 0.889 |

- The text survives well. Headings and figures lose the most.
- Paddle reduces the loss everywhere: Tesseract + paddle is the best fallback.
- Tables do slightly better on the scans for chem/phys. Not explained yet.

All scores, including WER, CER and paragraphs, are in `results/ocr/`.

## GROBID used

A rebuild on a Mac of the build behind the published numbers, which is
`3613fd1ff` + `62335317c` (the docs say `460a4d522`, which is wrong). Two
differences from the official run:

- CRF models instead of DeLFT for header, references, affiliations, citations
  and funding.
- pdfalto built from `kermitt2/pdfalto` `ad13f4e42`, for `-discardClippedText`.

On 20 original PDFs it reproduces the published scores exactly for chem/phys
and for 15 of 20 runs in life science.
