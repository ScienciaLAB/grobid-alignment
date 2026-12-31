# OCR for scanned PDFs

These scripts turn PDFs into scans, then run an OCR engine on the scans to get PDFs
that GROBID can read. The method and results are in
[docs/evaluation/ocr/readme.md](../../../docs/evaluation/ocr/readme.md).

## Files

| File | What it does |
|---|---|
| `pdf_to_scanned_pdf.py` | turns each PDF into a scan: page images, no text |
| `add_noise.py` | adds one scan noise to each scanned PDF |
| `run_tesseract.py` | runs Tesseract on the scans |
| `run_indra.py` | runs Indra on the scans |
| `run_doctr.py` | runs docTR on the scans |
| `text_layer.py` | writes the words of Indra or docTR on the scan as invisible text (used by `run_indra.py` and `run_doctr.py`) |
| `evaluate_ocr.py` | compares OCR text with the ground truth: NS, WER and CER |

## Install

```shell
pip install indra-ocr==1.3.1 pikepdf
```

docTR brings PyTorch, so give it its own environment (Python 3.11 or newer):

```shell
python -m venv ~/venvs/doctr-ocr
~/venvs/doctr-ocr/bin/pip install python-doctr==1.2.0 pikepdf pymupdf pillow
```

The `tesseract` command must be installed for all three engines: `text_layer.py` takes
its invisible font from it.

## Run

From the repository root, with `<corpus>` = `PMC_1943_lifescience` or
`PMC_2595_chem_phy`:

```shell
SCANS=data/sources/scanned/<corpus>

# 1. make the scans
python evaluation/pmc/ocr/pdf_to_scanned_pdf.py data/sources/<corpus>/pdf $SCANS/pdf

# 2. run one or more OCR engines
python evaluation/pmc/ocr/run_tesseract.py $SCANS/pdf $SCANS/ocr_tesseract
python evaluation/pmc/ocr/run_indra.py $SCANS/pdf $SCANS/ocr_indra
~/venvs/doctr-ocr/bin/python evaluation/pmc/ocr/run_doctr.py $SCANS/pdf $SCANS/ocr_doctr
```

Use `--limit 10` to try a few PDFs first and `--workers` to set how many run in
parallel (default 4). A stopped run can be started again: finished PDFs are skipped.
The OCR scripts write times and errors to `_run_log.jsonl` in the output folder.

## Make the noisy chem/phys scans

The clean scans and the split file (which noise
each paper gets) are in the
[bucket](https://huggingface.co/buckets/sciencialab/grobid-alignment-data), in
`sources/scanned_pdf/PMC_2595_chem_phy` and `sources/noisy_pdf`.

From the repository root, install the noise library (the `noise` extra in
`pyproject.toml`), then add the noise:

```shell
pip install -e ".[noise]"

python evaluation/pmc/ocr/add_noise.py \
  data/sources/scanned_pdf/PMC_2595_chem_phy \
  data/sources/noisy_pdf/PMC_2595_chem_phy \
  --split data/sources/noisy_pdf/split_PMC_2595_chem_phy.csv
```

The noisy PDFs are written to `data/sources/noisy_pdf/PMC_2595_chem_phy`.

## Evaluate Indra on Arabic

This test looks at the OCR text alone, without GROBID. The dataset comes from
[`output/synthetic`](https://github.com/ScienciaLAB/arabic-papers/tree/main/output/synthetic)
in the repository `ScienciaLAB/arabic-papers`. Put its files in
`data/sources/synthetic_71_arabic`:

| Folder or file | What it holds |
|---|---|
| `pdf/` | the 71 papers |
| `txt/` | the ground truth, one `.txt` per PDF with the same name |
| `json/` | the position and type of every line |
| `manifest.csv` | the list of papers and how each one was made |

From the repository root:

```shell
# 1. run Indra: one .txt per PDF
indra-ocr data/sources/synthetic_71_arabic/pdf/*.pdf \
  --format text --mode ocr --no-math \
  --out data/output_ocr/synthetic_71_arabic/indra_txt

# 2. compare with the ground truth
python evaluation/pmc/ocr/evaluate_ocr.py \
  data/sources/synthetic_71_arabic/txt \
  data/output_ocr/synthetic_71_arabic/indra_txt \
  --output evaluation/pmc/results/ocr/arabic_synthetic_Indra.json
```

Keep `--mode ocr`: without it, Indra may copy the text layer of the PDF instead of
reading the page.
