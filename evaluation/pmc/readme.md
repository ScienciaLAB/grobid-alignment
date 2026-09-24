# GROBID Text Extraction & PMC Comparison Pipeline

## Overview

This part of the project focuses on **extracting and structuring text from scientific documents** using **GROBID**, with additional comparison and alignment against **PubMed Central (PMC) XML files**.
The main objective is to evaluate how well GROBID performs when extracting structured textual information from diverse and complex document sources.

## Getting started

### Get the data

Download pmc dataset + Unzip the downloaded dataset and filter it to extract pdfs and nxml and match each PDF to it related nxml file

```shell
python download_process_data.py
```

### Extract text from PMC XMLs (ground truth)

```shell
python evaluation/pmc/output-processing/extract_txt.py \
  data/evaluation/pmc_oa/XMLs \
  data/evaluation/pmc_oa/txt
```

### Run Grobid inference

This script is needed because we measure the execution time at document level

```shell
python evaluation/pmc/inference/run_grobid_inference.py \
  --input data/evaluation/pmc_oa/pdf \
  --output data/evaluation/202512_2000_pmc/output/Grobid/raw \
  --threads 3
```

### Run GROBID with typed areas

Sends pre-prepared JSON areas (tables, figures, equations, headers, footers) to GROBID via the `typedAreas` parameter. The areas can come from PaddleOCR layout detection, caption merging, or any other source.

```shell
python evaluation/pmc/inference/run_grobid_typed_areas.py \
  data/evaluation/pmc_oa/pdf \
  data/evaluation/202512_2000_pmc/output/paddle_L_PMC_IGNORED \
  --url http://localhost:8070 \
  --output data/evaluation/202512_2000_pmc/output/Grobid/PMC_xml_ignore_areas \
  --workers 4
```

### Convert GROBID TEI XML to text:

```shell
python evaluation/pmc/output-processing/convert_grobid_tei_xml.py \
  -i data/evaluation/202512_2000_pmc/output/Grobid/PMC_xml_ignore_areas \
  -o data/evaluation/202512_2000_pmc/output/Grobid/grobid_txt
```

### Evaluate GROBID with paratext vs. PMC

```shell
python evaluation/pmc/evaluation_script.py \
  data/evaluation/pmc_oa/txt \
  data/evaluation/202512_2000_pmc/output/Grobid/PMC_txt_ignore_areas \
  --output data/evaluation/202512_2000_pmc/results/grobid_eval_ignore_areas.json
```

### Run GROBID with caption merging (distance strategy)

Uses the caption merging script to link captions to figures/tables, then sends the merged areas to GROBID.
This combines paratext detection with caption-to-figure/table linking for better area coverage.

```shell
# 1. Run PaddleOCR layout detection
python -m local.paddle_inference_batch data/evaluation/pmc_oa/pdf \
  -o data/evaluation/202512_2000_pmc/output/paddle_L_PMC \
  --model-name PP-DocLayout-L --cleanup-images

# 2. Merge captions with figures/tables using distance strategy
python -m local.caption_merging \
  data/evaluation/202512_2000_pmc/output/paddle_L_PMC \
  -o data/evaluation/202512_2000_pmc/output/paddle_L_PMC_caption_merged

# 3. Send to GROBID with merged typed areas
python evaluation/pmc/inference/run_grobid_typed_areas.py \
  data/evaluation/pmc_oa/pdf \
  data/evaluation/202512_2000_pmc/output/paddle_L_PMC_caption_merged \
  --url http://localhost:8070 \
  --output data/evaluation/202512_2000_pmc/output/Grobid/PMC_xml_caption_merged \
  --workers 4

# 4. Convert to text
python evaluation/pmc/output-processing/convert_grobid_tei_xml.py \
  -i data/evaluation/202512_2000_pmc/output/Grobid/PMC_xml_caption_merged \
  -o data/evaluation/202512_2000_pmc/output/Grobid/PMC_txt_caption_merged

# 5. Evaluate
python evaluation/pmc/evaluation_script.py \
  data/evaluation/pmc_oa/txt \
  data/evaluation/202512_2000_pmc/output/Grobid/PMC_txt_caption_merged \
  --output data/evaluation/202512_2000_pmc/results/grobid_caption_merged_eval.json
```

Results: NED 0.8299, F1 0.9130 (see `data/evaluation/202512_2000_pmc/results/grobid_no_ignore_areas_caption_eval.json`)

______________________________________________________________________

### Run dotsocr to process pdfs

```shell
python evaluation/pmc/inference/run_dotsOCR_inference.py \
  --pdf_folder data/evaluation/pmc_oa/pdf \
  --output_dir data/evaluation/202512_2000_pmc/output/dotsOCR/raw \
  --endpoint https://sk-datascience--dots-ocr-vllm-official-app-parse-documen-74f399.modal.run \
  --prompt_mode prompt_layout_all_en \
  --page_threads 64 \
  --output_format json_content \
  --csv_output data/evaluation/202512_2000_pmc/results/dotsocr_results.csv \
  --threads 4
```

### Run olmocr to process pdfs

```shell
python evaluation/pmc/inference/run_olmoocr_inference.py \
  --pdf_folder data/evaluation/pmc_oa/pdf \
  --output_dir data/evaluation/202512_2000_pmc/output/olmoCR/raw \
  --endpoint https://sana-khamassi5678--olmocr-v2-inference-upload.modal.run \
  --csv_output data/evaluation/202512_2000_pmc/results/olmocr_results.csv \
  --threads 4
```

### Run docling to process pdfs

```shell
python evaluation/pmc/inference/run_granite_docling_inference.py \
  --pdf_folder data/evaluation/pmc_oa/pdf \
  --output_dir data/evaluation/202512_2000_pmc/output/docling/raw \
  --endpoint https://sana-khamassi5678--docling-serve-modal-docling-serve-fas-691afb.modal.run/v1/convert/file \
  --csv_output data/evaluation/202512_2000_pmc/results/docling_results.csv \
  --threads 4
```

### Run qwen to process pdfs

```shell
python evaluation/pmc/inference/run_qwen_inference.py \
  --pdf_folder data/evaluation/pmc_oa/pdf \
  --output_dir data/evaluation/202512_2000_pmc/output/qwen/raw \
  --endpoint https://sana-khamaassi--extract-pdf.modal.run \
  --csv_output data/evaluation/202512_2000_pmc/results/qwen_results.csv \
  --threads 4
```

### Extract text from grobid output (TEI — the only supported path)

Both plain GROBID and GROBID+PP outputs are projected from their TEI-XML with
the same converter, so the two systems are always compared through identical
projection rules (the former JSON path, `convert_grobid_output.py`, merged
consecutive same-headed sections, dropped empty parent sections and excluded
back matter — it has been removed; see `docs/evaluation_audit.md`). Run GROBID
with `evaluation/pmc/inference/run_grobid_tei.py` (plain) or
`run_grobid_typed_areas.py` (GROBID+PP), then:

```shell
python evaluation/pmc/output-processing/convert_grobid_tei_xml.py \
  -i data/fulltext-evaluation/<corpus>/output/<Grobid|Grobid+PP>/raw \
  -o data/fulltext-evaluation/<corpus>/output/<Grobid|Grobid+PP>/txt
```

### Extract text from docling output

```shell
python evaluation/pmc/output-processing/convert_docling_output.py \
  --input data/evaluation/202512_2000_pmc/output/docling/raw \
  --output data/evaluation/202512_2000_pmc/output/docling/txt
```

### Extract text from dotsocr output

```shell
python evaluation/pmc/output-processing/convert_dotsOcr_output.py \
  --input data/evaluation/202512_2000_pmc/output/dotsOCR/raw \
  --output data/evaluation/202512_2000_pmc/output/dotsOCR/txt
```

### Extract text from olmocr output

```shell
python evaluation/pmc/output-processing/convert_olmocr_output.py \
  --input data/evaluation/202512_2000_pmc/output/olmoCR/raw \
  --output data/evaluation/202512_2000_pmc/output/olmoCR/txt
```

### Front matter, references and inline math (all Markdown/JSON converters)

The olmOCR, Docling, dotsOCR and MinerU converters share the rules in
`grobid_alignment_utils/projection.py`. They read only the system's own output,
never the reference:

- sections titled References/Bibliography, Abstract, Keywords or Authors are
  dropped (`EXCLUDED_HEADERS`);
- the front matter (title, authors, affiliations, abstract, keywords) is
  removed by `strip_front_matter`: everything before an Introduction/Background
  heading among the leading headings; otherwise the Abstract/Keywords section
  and what precedes it; otherwise, for papers with an unheaded introduction,
  everything before the first run of body text (long lines without
  affiliation, e-mail, date or abstract markers), dropping a title-like first
  heading;
- inline LaTeX (`$...$`, `\( ... \)`) is rendered to Unicode with
  `grobid_alignment_utils/latex_normalization.py`, as it is for the reference's
  `<tex-math>`.

Each converter writes `_front_matter_rules.tsv` next to the txt files, recording
which rule fired per document (`intro`, `front-section`, `lead-scan`,
`no-body-line`) so the cut can be audited. The former gold-anchored trim
(`txt_files_processing.py`, which cut the model text at the first line matching
the reference's opening words) has been removed.

### Evaluate GROBID vs. PMC

```shell
python evaluation/pmc/evaluation_script.py \
  data/evaluation/pmc_oa/txt \
  data/evaluation/202512_2000_pmc/output/Grobid/txt \
  --output data/evaluation/202512_2000_pmc/results/grobid_eval.json
```

### Evaluate dotsocr text

```shell
python evaluation/pmc/evaluation_script.py \
  data/evaluation/pmc_oa/txt \
  data/evaluation/202512_2000_pmc/output/dotsOCR/txt \
  --output data/evaluation/202512_2000_pmc/results/dotsOcr_eval.json
```

### Evaluate docling text

```shell
python evaluation/pmc/evaluation_script.py \
  data/evaluation/pmc_oa/txt \
  data/evaluation/202512_2000_pmc/output/docling/txt \
  --output data/evaluation/202512_2000_pmc/results/docling_eval.json
```

### Evaluate olmocr text

```shell
python evaluation/pmc/evaluation_script.py \
  data/evaluation/pmc_oa/txt \
  data/evaluation/202512_2000_pmc/output/olmoCR/txt \
  --output data/evaluation/202512_2000_pmc/results/olmocr_eval.json
```

### Evaluate grobid table

```shell
python evaluation/pmc/table_evaluation.py \
  data/evaluation/pmc_oa/XMLs \
  data/evaluation/202512_2000_pmc/output/Grobid/Grobid_9a50a78/raw \
  --output data/evaluation/202512_2000_pmc/results/grobid_table_eval.json \ 
  --workers 6
```

### Evaluate grobid table paratext

```shell
python evaluation/pmc/table_evaluation.py \data/evaluation/pmc_oa/XMLs \                                   
data/evaluation/202512_2000_pmc/output/Grobid/PMC_xml_ignore_areas \
--output data/evaluation/202512_2000_pmc/results/grobid_table_ignore_areas_eval.json \
--workers 6
```

### Evaluate tables and figures counts accros the GT, grobid and paddle paddle

```shell
python evaluation/pmc/paddle_eval.py \      
  data/evaluation/pmc_oa/XMLs \
  data/evaluation/202512_2000_pmc/output/Grobid/Grobid_9a50a78/raw \
  data/evaluation/202512_2000_pmc/output/paddle_L_PMC_IGNORED \
  --output data/evaluation/202512_2000_pmc/results/count_tab_fig_comparison.json \
  --workers 6
```

### Extarct statistics from pmc xml files

```shell
    python evaluation/pmc/corpus_statistics/compute_corpus_statistics.py \
    --xml-dir data/evaluation/pmc_oa/XMLs \
    --name PMC_OA \
    --output-dir evaluation/pmc/corpus_statistics/results/

```

### Generate charts from json statistics output file

```shell
python evaluation/pmc/corpus_statistics/visualization.py \
  --stats-json evaluation/pmc/corpus_statistics/results/PMC_CS_statistics.json \
  --output-dir evaluation/pmc/corpus_statistics/results/figures/
```

## Environment Variables

This project uses the following environment variables:

| Variable      | Description                       | Example Value                          |
| ------------- | --------------------------------- | -------------------------------------- |
| GROBID_SERVER | URL of your running GROBID server | https://\*\*\*\*\*\*\*\*\*\*\*\*.hf.space |
