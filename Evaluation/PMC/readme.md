# 🧩 Elaboration of ground truth from PMC XML files GROBID Text Extraction & PMC Comparison Pipeline

## 📘 Overview
This part of the project focuses on **extracting and structuring text from scientific documents** using **GROBID**, with additional comparison and alignment against **PubMed Central (PMC) XML files**.  
The main objective is to evaluate how well GROBID performs when extracting structured textual information from diverse and complex document sources.

## Getting started

###  Download pmc dataset + Unzip the downloaded dataset and filter it to extract pdfs and nxml and match each pdf to it related nxml file
python download_process_data.py

###  Extract text from PMC XMLs (ground truth)
python extract_txt.py ../../../data/evaluation/pmc_oa/XMLs ../../../data/evaluation/output/GroundTruth
###  Run grobid inference
python run_grobid_inference.py \
  --input ../../../data/evaluation/pmc_oa/pdf \
  --output ../../../data/evaluation/output/grobid/grobid_output \
  --threads 3

###  Run dotsocr to process pdfs
python run_dotsOCR_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdf  \
  --output_dir ../../../data/evaluation/output/dotsOCR/dotsocr_output \
  --endpoint https://sana-khamaassi--dots-ocr-vllm-official-app-parse-documen-4bd76a.modal.run \
  --prompt_mode prompt_layout_all_en \
  --num_threads 64 \
  --output_format json_content \
  --csv_output ../../../data/evaluation/inference/dotsocr_results.csv
###  Run olmocr to process pdfs
python run_olmoocr_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdf \
  --output_dir ../../../data/evaluation/output/olmoCR/olmocr_output \
  --endpoint https://sana-khamaassi--olmocr-v2-inference-upload.modal.run \
  --csv_output ../../../data/evaluation/inference/olmocr_results.csv \
  --num_threads 3
###  Run docling to process pdfs
python run_granite_docling_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdf \
  --output_dir ../../../data/evaluation/output/docling/docling_output \
  --endpoint https://sana-khamaassi--docling-serve-modal-docling-serve-fastap-f4af93.modal.run/v1/convert/file \
  --csv_output ../../../data/evaluation/inference/docling_results.csv \
  --num_threads 3
###  Run qwen to process pdfs
python run_qwen_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdf \
  --output_dir ../../../data/evaluation/output/qwen_output \
  --endpoint https://sana-khamaassi--extract-pdf.modal.run \
  --csv_output ../../../data/evaluation/inference/qwen_results.csv \
  --num_threads 3

###  Extract text from grobid output
python convert_grobid_output.py \
  --input ../../../data/evaluation/output/grobid/grobid_output \
  --output ../../../data/evaluation/output/grobid/grobid_txt

###  Extract text from docling output
python convert_docling_output.py \
  --input ../../../data/evaluation/output/docling/docling_output \
  --output ../../../data/evaluation/output/docling/docling_txt

###  Extract text from dotsocr output
python convert_dotsOcr_output.py \
  --input ../../../data/evaluation/output/dotsOCR/dotsocr_output \
  --output ../../../data/evaluation/output/dotsOCR/dots_txt
###  Extract text from olmocr output
python convert_olmocr_output.py \
  --input ../../../data/evaluation/output/olmoCR/olmocr_output \
  --output ../../../data/evaluation/output/olmoCR/olmocr_txt

###  Evaluate GROBID vs. PMC
python evaluation_script.py ../../data/evaluation/output/GroundTruth ../../data/evaluation/output/grobid/grobid_txt --out_file=grobid_eval.json

###  Evaluate dotsocr text
python evaluation_script.py ../../data/evaluation/output/GroundTruth ../../data/evaluation/output/dotsOCR/dots_txt --out_file=dotsOcr_eval.json

###  Evaluate docling text
python evaluation_script.py ../../data/evaluation/output/GroundTruth ../../data/evaluation/output/docling/docling_txt --out_file=docling_eval.json

###  Evaluate olmocr text
python evaluation_script.py ../../data/evaluation/output/GroundTruth ../../data/evaluation/output/olmoCR/olmocr_txt --out_file=olmocr_eval.json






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

| Variable        | Description                              | Example Value                          |
|-----------------|------------------------------------------|----------------------------------------|
| GROBID_SERVER   | URL of your running GROBID server        | https://************.hf.space          |





## total runtime and avg runtime inference using different models  
| Model    | GPU       | Documents | Avg Runtime per Document  | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|----------|-----------|-----------|---------------------------|------------------|------------------------------|----------------------------------|
| DotsOCR  | A100-40GB | 10        | 31.5s                     | 0.218562         | 0.021856                     | 21856                            |
| OlmoOCR  | A100-40GB | 10        | 50s                       | 0.592682         | 0.059268                     | 59268                            |
| Docling  | A100-40GB | 10        | 21s                       | 0.122770         | 0.012277                     | 12277                            |
| GROBID   | -         | 10        | 4.9s                      | N/A              | N/A                          |  
| Qwen.    | A100-40GB | 10        | 4m 52s (292s)             | 1.583722         | 0.158372                     | 158372                           |



## EVALUATION METRICS

--- Evaluation Summary ---

| Metric                                  | GROBID          | DotsOCR         | Docling         | Olmocr.              |
|-----------------------------------------|-----------------|-----------------|-----------------|----------------------|
| Avg NED (Higher is better)              | 0.7546375920    | 0.72310257544   | 0.75463759204   | 0.7075618006         |  
| Avg BLEU (Higher is better)             | 0.8227828015    | 0.73581016944   | 0.827349573     | 0.7820561754         |
| Avg ROUGE-L (Higher is better)          | 0.9252399419    | 0.84904072214   | 0.9309331975    | 0.8990157000         |
| Avg Exact Match (Higher is better)      | 0.0             | 0.0             | 0.0             | 0.0                  |
| Avg Reading Order (Higher is better)    | 0.9989473684    | 0.9094735330    | 0.99894736842   | 0.99894736842        |
| Documents Evaluated                     | 10              | 10              | 10              | 10                   |
| Documents Failed                        | 0               | 0               | 0               | 0                    |
| Total Docs Found                        | 10              | 10              | 10              | 10                   |



