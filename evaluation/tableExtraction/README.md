# Table Extraction Benchmark Evaluation Guide

This document summarizes the steps to properly evaluate GROBID  against the table extraction benchmark

## Overview of the Pipeline

Evaluating a dataset involves three main steps:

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

When you run the evaluation, the console outputs detailed metrics. However, the benchmark paper's `results.csv` uses a different naming convention.

Here is exactly how to map your console output to the `results.csv` format:

| results.csv Column | What it means | Your Console Output Metric |
| :--- | :--- | :--- |
| **Raw** | Table Detection F-Score | `F-score` |
| **Topology** | Structure Recognition | `GriTS_Top` |
| **Content** | Cell Content Recognition | `GriTS_Con` |
| **TEDS** | Overall Table Similarity | `TEDS` |

### Results (ICDAR)

#### Old tei Results

| Metric | Value |
| :--- | :--- |
| **F-score** | 0.1573 |
| **GriTS_Top** | 0.5699 |
| **GriTS_Con** | 0.4973 |
| **TEDS** | 0.4711 |

**Mapped to `results.csv` Format:**

```csv
Dataset,Model,Raw,Topology,Content,TEDS
ICDAR,grobid,0.16,0.13,0.12,0.11
```

#### New TEI Results

No predictions to evaluate.
Got empty predictions.json file

### Results (BRGM)

#### Old tei Results Results

| Metric | Value |
| :--- | :--- |
| **F-score** | 0.2118 |
| **GriTS_Top** | 0.0601 |
| **GriTS_Con** | 0.0232 |
| **TEDS** | 0.0323 |

**Mapped to `results.csv` Format:**

```csv
Dataset,Model,Raw,Topology,Content,TEDS
BRGM,grobid,0.15,0.09,0.07,0.06
```

#### New TEI Results

| Metric | Value |
| :--- | :--- |
| **F-score** | 0.0608 |
| **GriTS_Top** | 0.8572 |
| **GriTS_Con** | 0.6801 |
| **TEDS** | 0.5092 |
