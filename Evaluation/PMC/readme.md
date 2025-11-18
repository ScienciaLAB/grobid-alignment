# 🧩 Elaboration of ground truth from PMC XML files GROBID Text Extraction & PMC Comparison Pipeline

## 📘 Overview
This part of the project focuses on **extracting and structuring text from scientific documents** using **GROBID**, with additional comparison and alignment against **PubMed Central (PMC) XML files**.  
The main objective is to evaluate how well GROBID performs when extracting structured textual information from diverse and complex document sources.

## Getting started

### 1 Download pmc dataset + Unzip the downloaded dataset and filter it to extract pdfs and nxml and match each pdf to it related nxml file
python download_process_data.py

### 2 Extract text from PMC XMLs (ground truth)
python extract_txt.py ../../data/evaluation/pmc_oa/XMLs ../../data/evaluation/output/txt_from_xml

### 3 Run grobid inference
python run_grobid_inference.py \
  --input ../../data/evaluation/pmc_oa/pdf \
  --output ../../data/evaluation/output/results/grobid \
  --threads 4 

### 4 Extract text from grobid output
python convert_grobid_output.py \
  --input ../../data/evaluation/output/results/grobid \
  --output ../../data/evaluation/output/grobid_txt

### 5 Evaluate GROBID vs. PMC
python evaluation_script.py ../../data/evaluation/output/txt_from_xml ../../data/evaluation/output/grobid_txt
### 6 Run dotsocr to process pdfs
python run_dotsOCR_inference.py \
  --pdf_folder ../data/pmc_oa/pdf \
  --output_dir ../../data/evaluation/output/dotsocr \
  --endpoint https://sana-khamaassi--dots-ocr-vllm-official-app-parse-documen-4bd76a.modal.run \
  --prompt_mode prompt_layout_all_en \
  --num_threads 64 \
  --output_format markdown_content \
  --csv_output csv_infrenece_runtime/dotsocr_results.csv
### 7 Run olmocr to process pdfs
python run_olmocr_inference.py \
  --pdf_folder ../data/pmc_oa/pdf \ 
  --output_dir ../../data/evaluation/output/olmocr_outputs \
  --endpoint https://sana-khamaassi--olmocr-v2-inference-upload.modal.run/ \
  --csv_output csv_infrenece_runtime/olmocr_results.csv \
  --num_threads 3
### 8 Run docling
python run_granite_docling_inference.py \
  --pdf_folder ../data/pmc_oa/pdf \
  --output_dir ../../data/evaluation/output/docling_outputs \
  --endpoint https://sana-khamaassi--docling-serve-modal-docling-serve-fastap-f4af93.modal.run/v1/convert/file \
  --csv_output csv_infrenece_runtime/docling_results.csv \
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

### dotsOcr model with A100-40gb gpu
DotsOCR processing complete! Results saved to dotsocr_results.csv
Processed 10 documents: 10 succeeded, 0 failed
Average runtime per document: 0:00:34
Total cost: $0.397302
Average cost per document: $0.039730
### olmocr model with A100-40gb gpu
OlmoOCR processing complete! Results saved to olmocr_results.csv
Processed 10 documents: 10 succeeded, 0 failed
Average runtime per document: 0:00:47
Total cost: $0.556964
Average cost per document: $0.055696 
### docling output 
DocLing processing complete! Results saved to docling_results.csv
Processed 10 documents: 10 succeeded, 0 failed
Average runtime per document: 0:00:30
Total cost: $0.176915
Average cost per document: $0.017691
### grobid output 
Processing completed: 10 out of 10 files processed
GROBID processing completed successfully.
Total documents processed: 10
Total runtime: 0:00:49 (49.06 seconds)
Average time per document: 0:00:04 (4.91 seconds)


