# Table Extraction Benchmark Evaluation Guide

This document summarizes the steps to properly evaluate GROBID and paddlepaddle against the table extraction benchmark

## Overview of the Pipeline

1. **Inference**: Generate TEI XML files using GROBID we already did that, in this link https://www.swisstransfer.com/d/fd611752-9c92-479e-bea6-16704715da3e .
1. **Conversion**: Convert the TEI XML files into `predictions_grobid.json` using `generate_grobid_pred.py`.
1. **Evaluation**: Compare the predictions against the ground truth using `run_eval.sh`.

______________________________________________________________________

## 1. How to Run the Evaluation (Step-by-Step)

Here are the exact commands to evaluate a dataset (e.g., `idcar` using the `tei_xml` outputs):

### Step 1: Convert XML to Predictions JSON

```bash
cd ../Evaluation/tableExtraction/table-extraction-benchmark
source .venv/bin/activate

python src/inference/external_models/generate_grobid_pred.py \
  --dataset idcar \
  --XML_dir ../data/new_data/idcar/stad_grobid/ \
  --im ../Evaluation/tableExtraction/ground_truth/idcar/images/ \
  --save_dir grobid-alignment/Evaluation/tableExtraction/predictions/idcar/
```

### Step 2: Run the Evaluation

```bash

# Make sure the results directory exists
mkdir -p /Users/mandamac1/Downloads/grobid-alignment/Evaluation/tableExtraction/results/idcar/token/

/Users/mandamac1/Downloads/grobid-alignment/Evaluation/tableExtraction/table-extraction-benchmark/src/evaluation/run_eval.sh \
  grobid \
  idcar \
  grobid-alignment/Evaluation/tableExtraction/predictions/idcar/ \
  token \
  /grobid-alignment/Evaluation/tableExtraction/results/idcar/token/
```

*(You can change `token` to `bbox` depending on which evaluation mode you want to run).*

______________________________________________________________________

## 2. Results

When we run the evaluation, the output displayed more detailed metrics. However, the benchmark paper's `results.csv` uses a different naming convention.

Here is exactly how we map the output to the `results.csv` format:

| results.csv Column | What it means | Output Metric |
| :--- | :--- | :--- |
| **Raw** | Table Detection F-Score | `F-score` |
| **Topology** | Structure Recognition | `GriTS_Top` |
| **Content** | Cell Content Recognition | `GriTS_Con` |
| **TEDS** | Overall Table Similarity | `TEDS` |

### Results (ICDAR)

| Metric | Plain GROBID | GROBID + PaddlePaddle (Bbox) | GROBID + PaddlePaddle (Token) |
| :--- | :--- | :--- | :--- |
| **Ground truths** | - | 156 | 156 |
| **Precision** | - | 0.8750 | 0.6250 |
| **Recall** | - | 0.1795 | 0.1282 |
| **F-score** | 0.16 | 0.2979 | 0.2128 |
| **EPrecision** | - | 0.7655 | 0.5226 |
| **ERecall** | - | 0.1570 | 0.1072 |
| **EF-score** | - | 0.2606 | 0.1779 |
| **EPrecision5** | - | 0.7290 | 0.4461 |
| **ERecall5** | - | 0.1495 | 0.0915 |
| **EF5-score** | - | 0.2482 | 0.1519 |
| **GriTS_Top** | 0.13 | 0.7827 | 0.7827 |
| **GriTS_Con** | 0.12 | 0.6667 | 0.6667 |
| **TEDS** | 0.11 | 0.6164 | 0.6164 |

### Results (BRGM)

| Metric | Plain GROBID | GROBID + PaddlePaddle (Bbox) | GROBID + PaddlePaddle (Token) |
| :--- | :--- | :--- | :--- |
| **Ground truths** | - | 346 | 346 |
| **Precision** | - | 0.9446 | 0.7011 |
| **Recall** | - | 0.7399 | 0.5491 |
| **F-score** | 0.15 | 0.8298 | 0.6159 |
| **EPrecision** | - | 0.6112 | 0.4651 |
| **ERecall** | - | 0.4787 | 0.3643 |
| **EF-score** | - | 0.5369 | 0.4086 |
| **EPrecision5** | - | 0.4919 | 0.3201 |
| **ERecall5** | - | 0.3853 | 0.2507 |
| **EF5-score** | - | 0.4321 | 0.2812 |
| **GriTS_Top** | 0.09 | 0.7803 | 0.7825 |
| **GriTS_Con** | 0.07 | 0.6852 | 0.6891 |
| **TEDS** | 0.06 | 0.6120 | 0.6154 |

### Results (Pubtables)

| Metric | Plain GROBID | GROBID + PaddlePaddle (Bbox) | GROBID + PaddlePaddle (Token) |
| :--- | :--- | :--- | :--- |
| **Ground truths** | - | 55990 | - |
| **Precision** | - | 0.9609 | - |
| **Recall** | - | 0.6399 | - |
| **F-score** | 0.67 | 0.7682 | - |
| **EPrecision** | - | 0.8892 | - |
| **ERecall** | - | 0.5922 | - |
| **EF-score** | - | 0.7109 | - |
| **EPrecision5** | - | 0.8634 | - |
| **ERecall5** | - | 0.5749 | - |
| **EF5-score** | - | 0.6902 | - |
| **GriTS_Top** | 0.59 | 0.8811 | - |
| **GriTS_Con** | 0.51 | 0.7591 | - |
| **TEDS** | 0.47 | 0.7112 | - |

### Results (Table arxiv)

| Metric | Plain GROBID | GROBID + PaddlePaddle (Bbox) | GROBID + PaddlePaddle (Token) |
| :--- | :--- | :--- | :--- |
| **Ground truths** | - | 6308 | 6308 |
| **Precision** | - | 0.8763 | 0.5161 |
| **Recall** | - | 0.3448 | 0.2031 |
| **F-score** | 0.43 | 0.4949 | 0.2915 |
| **EPrecision** | - | 0.6653 | 0.3525 |
| **ERecall** | - | 0.2618 | 0.1387 |
| **EF-score** | - | 0.3757 | 0.1990 |
| **EPrecision5** | - | 0.5834 | 0.2419 |
| **ERecall5** | - | 0.2296 | 0.0952 |
| **EF5-score** | - | 0.3295 | 0.1366 |
| **GriTS_Top** | 0.39 | 0.8244 | 0.8275 |
| **GriTS_Con** | 0.31 | 0.6260 | 0.6328 |
| **TEDS** | 0.28 | 0.5497 | 0.5556 |
