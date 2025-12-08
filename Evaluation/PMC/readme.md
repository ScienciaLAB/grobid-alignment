# 🧩 Elaboration of ground truth from PMC XML files GROBID Text Extraction & PMC Comparison Pipeline

## 📘 Overview
This part of the project focuses on **extracting and structuring text from scientific documents** using **GROBID**, with additional comparison and alignment against **PubMed Central (PMC) XML files**.  
The main objective is to evaluate how well GROBID performs when extracting structured textual information from diverse and complex document sources.

## Getting started

### Get the data 

Download pmc dataset + Unzip the downloaded dataset and filter it to extract pdfs and nxml and match each pdf to it related nxml file
```shell
python download_process_data.py
```

###  Extract text from PMC XMLs (ground truth)
python extract_txt.py ../../../data/evaluation/pmc_oa/nxml_2000_PMC ../../../data/evaluation/pmc_oa/GT_2000_PMC


### Run GROBID inference
This script is needed because we measure the execution time at document level
```shell
python run_grobid_inference.py \
  --input ../../../data/evaluation/pmc_oa/pdfs_2000_PMC \
  --output ../../../data/evaluation/202512_2000_pmc/output/Grobid/raw \
  --threads 3
```

###  Run dotsocr to process pdfs
```shell
python run_dotsOCR_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdfs_2000_PMC  \
  --output_dir ../../../data/evaluation/202512_2000_pmc/output/dotsOCR/raw \
  --endpoint https://sk-datascience--dots-ocr-vllm-official-app-parse-documen-74f399.modal.run \
  --prompt_mode prompt_layout_all_en \
  --num_threads 64 \
  --output_format json_content \
  --csv_output ../../../data/evaluation/202512_2000_pmc/results/dotsocr_results.csv 
  --threads 3

###  Run olmocr to process pdfs
```shell
python run_olmoocr_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdfs_2000_PMC \
  --output_dir ../../../data/evaluation/202512_2000_pmc/output/olmoCR/raw \
  --endpoint https://sana-khamassi5678--olmocr-v2-inference-upload.modal.run \
  --csv_output ../../../data/evaluation/202512_2000_pmc/results/olmocr_results.csv \
  --num_threads 3
```
###  Run docling to process pdfs
```shell
python run_granite_docling_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdfs_2000_PMC \
  --output_dir ../../../data/evaluation/202512_2000_pmc/output/docling/raw \
  --endpoint https://sana-khamassi5678--docling-serve-modal-docling-serve-fas-691afb.modal.run/v1/convert/file \
  --csv_output ../../../data/evaluation/202512_2000_pmc/results/docling_results.csv \
  --num_threads 10
```
###  Run qwen to process pdfs
```shell
python run_qwen_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdfs_2000_PMC \
  --output_dir ../../../data/evaluation/202512_2000_pmc/output/docling/raw \
  --endpoint https://sana-khamaassi--extract-pdf.modal.run \
  --csv_output ../../../data/evaluation/202512_2000_pmc/results/qwen_results.csv \
  --num_threads 3
```

###  Extract text from grobid output
```shell
python convert_grobid_output.py \
  --input ../../../data/evaluation/202512_2000_pmc/output/Grobid/raw \
  --output ../../../data/evaluation/202512_2000_pmc/output/Grobid/txt
```

###  Extract text from docling output
```shell
python convert_docling_output.py \
  --input ../../../data/evaluation/202512_2000_pmc/output/docling/raw \
  --output ../../../data/evaluation/202512_2000_pmc/output/docling/txt

###  Extract text from dotsocr output
```shell
python convert_dotsOcr_output.py \
  --input ../../../data/evaluation/202512_2000_pmc/output/dotsOCR/raw \
  --output ../../../data/evaluation/202512_2000_pmc/output/dotsOCR/txt
```
###  Extract text from olmocr output
```shell
python convert_olmocr_output.py \
  --input ../../../data/evaluation/202512_2000_pmc/output/olmoCR/raw \
  --output ../../../data/evaluation/202512_2000_pmc/output/olmoCR/txt
```
###  Evaluate GROBID vs. PMC
python evaluation_script.py ../../data/evaluation/pmc_oa/GT_2000_PMC ../../data/evaluation/202512_2000_pmc/output/Grobid/txt --output ../../data/evaluation/202512_2000_pmc/results/grobid_eval.json

###  Evaluate dotsocr text
python evaluation_script.py ../../data/evaluation/pmc_oa/GT_2000_PMC ../../data/evaluation/202512_2000_pmc/output/dotsOCR/txt --output ../../data/evaluation/202512_2000_pmc/results/dotsOcr_eval.json

###  Evaluate docling text
python evaluation_script.py ../../data/evaluation/pmc_oa/GT_2000_PMC ../../data/evaluation/202512_2000_pmc/output/docling/txt --output ../../data/evaluation/202512_2000_pmc/results/docling_eval.json

###  Evaluate olmocr text
python evaluation_script.py ../../data/evaluation/pmc_oa/GT_2000_PMC ../../data/evaluation/202512_2000_pmc/output/olmoCR/txt --output ../../data/evaluation/202512_2000_pmc/results/olmocr_eval.json






---

## 🧾 Project Structure

```
PMC/
│
├── data/
│   ├── pmc_oa/
│   │   ├── pdfs/                    # Original PDFs
│   │   └── XMLs/                 # PMC .nxml files (ground truth)
│   │   └── tar/    
│   │ 
│   └── output/
│       └── grobid_txt/              # extracted text from GROBID JSON outputs
│       └── txt_from_xml/            # Extracted text from nxml files
│       └── eval_results/            # contains evaluation results
│       └── results/grobid/          # contains grobid output inference
├── scripts/
│   ├── convert_grobid_output.py          # Extract + group text by section from GROBID JSON
│   └── extract_txt.py                   # Parse and extract text from PMC .nxml
│   └── run_grobid_inference.py          # run grobid inference
│   └── evaluation_script.py          # contains evaluation script
│   └── download_process_data.py         # file to download the tar folder from pmc_oa, unzip the files and extract the pdf and nxml files
│
│
└──
```
## Environment Variables

This project uses the following environment variables:

| Variable        | Description                              | Example Value                        |
|-----------------|------------------------------------------|--------------------------------------|
| GROBID_SERVER   | URL of your running GROBID server        | https://************.hf.space        |



## Evaluation metrics

### Performances and costs  
| Model    | GPU       | Documents | Avg Runtime per Document | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|----------|-----------|-----------|--------------------------|------------------|------------------------------|----------------------------------|
| DotsOCR  | A100-40GB | 10        | 31.5s                    | 0.218562         | 0.021856                     | 21856                            |
| OlmoOCR  | A100-40GB | 10        | 50s                      | 0.592682         | 0.059268                     | 59268                            |
| Docling  | A100-40GB | 10        | 21s                      | 0.122770         | 0.012277                     | 12277                            |
| GROBID   | -         | 10        | 4.9s                     | N/A              | N/A                          |  
| Qwen.    | A100-40GB | 10        | 292s (4:52)              | 1.583722         | 0.158372                     | 158372                           |


## total runtime and avg rutime inference using diffrent models  
| Model   | GPU       | Documents | Avg Runtime per Document  | Total Runtime  | Total Cost (USD) | Avg Cost per Document |
| ------- | --------- | --------- | --------------------------| -------------- | ---------------- | --------------------- |
| DotsOCR | A100-40GB | 1943      | -----                     | 06:45:00s.     | $15              | ----------            |
| OlmoOCR | A100-40GB | 1943      | -----                     | 05:56:00s      | $14,32           | $0.05926              |
| Docling | A100-40GB | 1943      | 7.41s                     | 04:07:00s      | $6               | $0.003                |
| GROBID  | cpu       | 1943      | 1.64s                     | 0:53:57        | N/A              | N/A                   |
| Qwen.   | A100-40GB | 1943      | -----                     | -------------- | --------         | ---------             |

### Text extraction quality comparison

| Metric                                  | GROBID  | DotsOCR | Docling   | Olmocr  |
|-----------------------------------------|---------|---------|-----------|---------|
| Avg NED (Higher is better)              | 0.7596  | 0.7231  | 0.7546    | 0.7075  |  
| Avg BLEU (Higher is better)             | 0.7957  | 0.7358  | 0.8273    | 0.7820  |
| Avg ROUGE-L (Higher is better)          | 0.8785  | 0.8490  | 0.9309    | 0.8990  |
| Avg Exact Match (Higher is better)      | 0.0     | 0.0     | 0.0       | 0.0     |
| Avg Reading Order (Higher is better)    | 0.9893  | 0.9094  | 0.9989    | 0.9989  |
| Documents Evaluated                     | 10      | 10      | 10        | 10      |


--- Evaluation Summary ---
| Metric                           | docling  | grobid  | olmocr | dotsocr|
|----------------------------------|----------|---------|--------|--------|
| Avg NED (Higher is better)       | 0.7716   | 0.7627  | 0.7847 | 0.7051 |
| Avg Precision (Higher is better) | 0.8580   | 0.8678  | 0.8678 | 0.8166 |
| Avg Recall (Higher is better)    | 0.9037   | 0.9288  | 0.9321 | 0.9194 |
| Avg F1 (Higher is better)        | 0.8773   | 0.8945  | 0.8962 | 0.8592 |
| Avg ROUGE-L (Higher is better)   | 0.9035   | 0.8983  | 0.9131 | 0.8493 |
| Avg Reading Order (Higher better)| 0.2961   | 0.5192  | 0.2909 | 0.0858 |
| Avg Coverage (Higher is better)  | 0.7852   | 0.7875  | 0.8139 | 0.7396 |
| Documents Evaluated              | 1943     | 1943    | 1942   | 1943   |
| Documents Failed                        | 0       | 0       | 0         | 0       |
| Total Docs Found                 | 1943     | 1943    | 1942   | 1943   |



## 📊 Evaluation Charts

### Metrics 
![Metrics Comparison](./assets/metrics_radar.png)

### Runtime Comparison
![Runtime Comparison](./assets/runtime_cost.png)

### Cost per 1 million documents
![Cost per 1 million documents](./assets/cost_per_million.png)