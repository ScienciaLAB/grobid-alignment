# OCR for scanned PDFs

These scripts turn PDFs into scans, then run an OCR engine on the scans to get PDFs
that GROBID can read. The method and results are in
[docs/evaluation/ocr/readme.md](../../../docs/evaluation/ocr/readme.md).

## Files

| File | What it does |
|---|---|
| `pdf_to_scanned_pdf.py` | turns each PDF into a scan: page images, no text |
| `run_tesseract.py` | runs Tesseract on the scans |
| `run_indra.py` | runs Indra on the scans |
| `text_layer.py` | writes Indra's words on the scan as invisible text (used by `run_indra.py`) |

## Install

```shell
pip install indra-ocr==1.3.1 pikepdf
```

## Run

From the repository root, with `<corpus>` = `PMC_1943_lifescience` or
`PMC_2595_chem_phy`:

```shell
SCANS=data/sources/scanned/<corpus>

# 1. make the scans
python evaluation/pmc/ocr/pdf_to_scanned_pdf.py data/sources/<corpus>/pdf $SCANS/pdf

# 2. run one OCR engine, or both
python evaluation/pmc/ocr/run_tesseract.py $SCANS/pdf $SCANS/ocr_tesseract
python evaluation/pmc/ocr/run_indra.py $SCANS/pdf $SCANS/ocr_indra
```

Use `--limit 10` to try a few PDFs first and `--workers` to set how many run in
parallel (default 4). A stopped run can be started again: finished PDFs are skipped.
The OCR scripts write times and errors to `_run_log.jsonl` in the output folder.
