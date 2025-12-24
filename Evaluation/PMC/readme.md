# 🧩 Elaboration of ground truth from PMC XML files GROBID Text Extraction & PMC Comparison Pipeline

## 📘 Overview

This part of the project focuses on **extracting and structuring text from scientific documents** using **GROBID**, with additional comparison and alignment against **PubMed Central (PMC) XML files**.\
The main objective is to evaluate how well GROBID performs when extracting structured textual information from diverse and complex document sources.

## Getting started

### Get the data

Download pmc dataset + Unzip the downloaded dataset and filter it to extract pdfs and nxml and match each PDF to it related nxml file

```shell
python download_process_data.py
```

### Extract text from PMC XMLs (ground truth)

python Evaluation/PMC/output_processing/extract_txt.py \
data/evaluation/pmc_oa/XMLs \
data/evaluation/pmc_oa/txt

### Run Grobid inference

This script is needed because we measure the execution time at document level

python Evaluation/PMC/inference_scripts/run_grobid_inference.py \
--input data/evaluation/pmc_oa/pdf \
--output data/evaluation/202512_2000_pmc/output/Grobid/raw \
--threads 3

### Run dotsocr to process pdfs

python Evaluation/PMC/inference_scripts/run_dotsOCR_inference.py \
--pdf_folder data/evaluation/pmc_oa/pdf \
--output_dir data/evaluation/202512_2000_pmc/output/dotsOCR/raw \
--endpoint https://sk-datascience--dots-ocr-vllm-official-app-parse-documen-74f399.modal.run \
--prompt_mode prompt_layout_all_en \
--num_threads 64 \
--output_format json_content \
--csv_output data/evaluation/202512_2000_pmc/results/dotsocr_results.csv \
--threads 3

### Run olmocr to process pdfs

python Evaluation/PMC/inference_scripts/run_olmoocr_inference.py \
--pdf_folder data/evaluation/pmc_oa/pdf \
--output_dir data/evaluation/202512_2000_pmc/output/olmoCR/raw \
--endpoint https://sana-khamassi5678--olmocr-v2-inference-upload.modal.run \
--csv_output data/evaluation/202512_2000_pmc/results/olmocr_results.csv \
--num_threads 3

### Run docling to process pdfs

python Evaluation/PMC/inference_scripts/run_granite_docling_inference.py \
--pdf_folder data/evaluation/pmc_oa/pdf \
--output_dir data/evaluation/202512_2000_pmc/output/docling/raw \
--endpoint https://sana-khamassi5678--docling-serve-modal-docling-serve-fas-691afb.modal.run/v1/convert/file \
--csv_output data/evaluation/202512_2000_pmc/results/docling_results.csv \
--num_threads 10

### Run qwen to process pdfs

python Evaluation/PMC/inference_scripts/run_qwen_inference.py \
--pdf_folder data/evaluation/pmc_oa/pdf \
--output_dir data/evaluation/202512_2000_pmc/output/qwen/raw \
--endpoint https://sana-khamaassi--extract-pdf.modal.run \
--csv_output data/evaluation/202512_2000_pmc/results/qwen_results.csv \
--num_threads 3

### Run marker to process pdfs

python Evaluation/PMC/inference_scripts/run_marker_batch.py \
--pdf_folder data/evaluation/pmc_oa/pdf \
--output_dir data/evaluation/202512_2000_pmc/output/Marker/raw \
--csv_output data/evaluation/202512_2000_pmc/results/marker_results.csv \
--output_format markdown \
--num_workers 4 \
--chunk_size 20

### Extract text from grobid output

python Evaluation/PMC/output_processing/convert_grobid_output.py \
--input data/evaluation/202512_2000_pmc/output/Grobid/raw \
--output data/evaluation/202512_2000_pmc/output/Grobid/txt

### Extract text from docling output

python Evaluation/PMC/output_processing/convert_docling_output.py \
--input data/evaluation/202512_2000_pmc/output/docling/raw \
--output data/evaluation/202512_2000_pmc/output/docling/txt

### Extract text from dotsocr output

python Evaluation/PMC/output_processing/convert_dotsOcr_output.py \
--input data/evaluation/202512_2000_pmc/output/dotsOCR/raw \
--output data/evaluation/202512_2000_pmc/output/dotsOCR/txt

### Extract text from olmocr output

python Evaluation/PMC/output_processing/convert_olmocr_output.py \
--input data/evaluation/202512_2000_pmc/output/olmoCR/raw \
--output data/evaluation/202512_2000_pmc/output/olmoCR/txt

### Evaluate GROBID vs. PMC

python Evaluation/PMC/evaluation_script.py \
data/evaluation/pmc_oa/txt \
data/evaluation/202512_2000_pmc/output/Grobid/txt \
--output data/evaluation/202512_2000_pmc/results/grobid_eval.json

### Evaluate dotsocr text

python Evaluation/PMC/evaluation_script.py \
data/evaluation/pmc_oa/txt \
data/evaluation/202512_2000_pmc/output/dotsOCR/txt \
--output data/evaluation/202512_2000_pmc/results/dotsOcr_eval.json

### Evaluate docling text

python Evaluation/PMC/evaluation_script.py \
data/evaluation/pmc_oa/txt \
data/evaluation/202512_2000_pmc/output/docling/txt \
--output data/evaluation/202512_2000_pmc/results/docling_eval.json

### Evaluate olmocr text

python Evaluation/PMC/evaluation_script.py \
data/evaluation/pmc_oa/txt \
data/evaluation/202512_2000_pmc/output/olmoCR/txt \
--output data/evaluation/202512_2000_pmc/results/olmocr_eval.json

## get rid if header section in the model outputs

python Evaluation/PMC/output_processing/txt_files_processing.py \
--gt_dir data/evaluation/pmc_oa/txt \
--model_dir data/evaluation/202512_2000_pmc/output/dotsOCR/txt

## Environment Variables

This project uses the following environment variables:

| Variable        | Description                              | Example Value                        |
|-----------------|------------------------------------------|--------------------------------------|
| GROBID_SERVER   | URL of your running GROBID server        | https://\*\*\*\*\*\*\*\*\*\*\*\*.hf.space        |
