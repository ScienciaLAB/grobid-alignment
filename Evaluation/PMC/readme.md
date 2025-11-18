# 🧩 Elaboration of ground truth from PMC XML files GROBID Text Extraction & PMC Comparison Pipeline

## 📘 Overview
This part of the project focuses on **extracting and structuring text from scientific documents** using **GROBID**, with additional comparison and alignment against **PubMed Central (PMC) XML files**.  
The main objective is to evaluate how well GROBID performs when extracting structured textual information from diverse and complex document sources.

## Getting started

### 1 Download pmc dataset + Unzip the downloaded dataset and filter it to extract pdfs and nxml and match each pdf to it related nxml file
python download_process_data.py

### 2 Extract text from PMC XMLs (ground truth)
python extract_txt.py ../../../data/evaluation/pmc_oa/XMLs ../../../data/evaluation/output/GroundTruth

### 3 Run grobid inference
python run_grobid_inference.py \
  --input ../../../data/evaluation/pmc_oa/pdf \
  --output ../../../data/evaluation/output/grobid/grobid_output \
  --threads 4 

### 4 Extract text from grobid output
python convert_grobid_output.py \
  --input ../../../data/evaluation/output/grobid/grobid_output \
  --output ../../../data/evaluation/output/grobid/grobid_txt

### 5 Evaluate GROBID vs. PMC
python evaluation_script.py ../../data/evaluation/output/GroundTruth ../../data/evaluation/output/grobid/grobid_txt
### 6 Run dotsocr to process pdfs
python run_dotsOCR_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdf  \
  --output_dir ../../../data/evaluation/output/dotsOCR/dotsocr_output \
  --endpoint https://sana-khamaassi--dots-ocr-vllm-official-app-parse-documen-4bd76a.modal.run \
  --prompt_mode prompt_layout_all_en \
  --num_threads 64 \
  --output_format json_content \
  --csv_output ../../../data/evaluation/inference/dotsocr_results.csv
### 7 Run olmocr to process pdfs
python run_olmoocr_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdf \
  --output_dir ../../../data/evaluation/output/olmoCR/olmocr_output \
  --endpoint https://sana-khamaassi--olmocr-v2-inference-upload.modal.run \
  --csv_output ../../../data/evaluation/inference/olmocr_results.csv \
  --num_threads 3
### 8 Run docling
python run_granite_docling_inference.py \
  --pdf_folder ../../../data/evaluation/pmc_oa/pdf \
  --output_dir ../../../data/evaluation/output/docling/docling_output \
  --endpoint https://sana-khamaassi--docling-serve-modal-docling-serve-fastap-f4af93.modal.run/v1/convert/file \
  --csv_output ../../../data/evaluation/inference/docling_results.csv \
  --num_threads 3


### **PubMed Central (PMC) Dataset**
- To generate the ground-truth for our pipeline evaluation, we used **PMC XML files** (official structured full-text files from the PubMed Central Open Access Subset).  
- These XML files serve as **ground truth references**

## ⚙️ Processing Steps

### **1. GROBID inference **
Each PDF is processed with **GROBID** to extract structured data in JSON format.  
The GROBID output typically includes:
```json
{
  "body_text": [
    {
      "id": "p_06483f37",
      "text": "AML comprises a group of malignant neoplastic disorders...",
      "head_section": "Introduction"
    }
  ]
}
```

---

### **2. Section-based Text Structuring**
Extract body content from grobid output.

**Output example:**
```
## Introduction
AML comprises a group of malignant neoplastic disorders...
In AML, recent studies showed that patients with progressive AML...

## Methods
Samples were collected and processed using...
```

---

### **3. PMC XML Parsing**
We also parse PMC `.nxml` files to extract the same structural elements:
- Section titles (`<title>`)
- Paragraphs (`<p>`)

This allows for a **direct comparison** between:
- GROBID-extracted text (from PDFs)
- PMC “gold-standard” structured text (from XML)


### **4. Evaluation using applied metrics by omnidocbench**

The evaluation was inspired by the OmniDocBench methodology and applied four metrics: Normalized Edit Distance (NED), BLEU, ROUGE-L and Exact Match (EM), these metrics were used to evaluate the quality of the text extracted by grobid.
For evaluating reading order we used (Kendal tau correlation).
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
| GROBID_SERVER   | URL of your running GROBID server        | https://************.hf.space              |




## total runtime and avg rutime inference using diffrent models  

| Model    | GPU        | Documents | Avg Runtime per Document | Total Cost (USD) | Avg Cost per Document |
|----------|------------|-----------|---------------------------|-------------------|------------------------|
| DotsOCR  | A100-40GB  | 10        | 34s                       | $0.397302         | $0.039730              |
| OlmoOCR  | A100-40GB  | 10        | 53s                       | $0.626760         | $0.062676              |
| Docling  | A100-40GB  | 10        | 30s                       | $0.176915         | $0.017691              |
| GROBID   | A100-40G   | 10        | 4.9s                      | N/A               | N/A                    |


## teVALUATION METRICS

| Metric              | GROBID        | DotsOCR       |
|---------------------|---------------|---------------|
| Avg NED             | 0.6888921526  | 0.4227173337  |
| Avg BLEU            | 0.7014997594  | 0.5992132220  |
| Avg ROUGE-L         | 0.7956964338  | 0.7093807107  |
| Avg Exact Match     | 0.0291262136  | 0.0           |
| Avg Reading Order   | 0.8184421303  | 0.9019248330  |
| Documents Evaluated | 103           | 10            |
| Documents Failed    | 0             | 0             |
| Total Docs Found    | 103           | 10            |
