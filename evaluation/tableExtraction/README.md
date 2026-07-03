# Table Extraction Benchmark Evaluation Guide

This document summarizes the steps to properly evaluate GROBID and paddlepaddle against the table extraction benchmark

## Overview of the Pipeline

1. **Inference**: Generate TEI XML files using GROBID we already did that, in this link https://www.swisstransfer.com/d/fd611752-9c92-479e-bea6-16704715da3e .
1. **Conversion**: Convert the TEI XML files into `predictions_grobid.json` using `generate_grobid_pred.py`.
1. **Evaluation**: Compare the predictions against the ground truth using `run_eval.sh`.

______________________________________________________________________

## 1. How to Run the Evaluation (Step-by-Step)

Before running the evaluation, please ensure the initial environment setup.

### Initial Setup and Prerequisites

1. **Download the Ground Truth Datasets**:
   After cloning the repository, you must download the ground truth datasets and place them in the `data/` folder.

   - Rename the dataset directories accordingly: `pub`, `arx`, `brgm`, and `idcar`.
   - Ensure that each dataset folder contains the following subfolders: `test`, `html`, `word`, `pdfs`, `images`.

1. **Update the Evaluation Script Path**:
   The author of the benchmark hardcoded their local path in the evaluation script. You must modify it to match your system.

   - Open `src/evaluation/run_eval.sh`.
   - Find the line with `DATA="..."` and change it to the actual path where your ground truth data is stored.

1. **Download Missing Models**:
   The pre-trained model weights are required but not included. Download the following files and place them inside the `configs/` folder:

   - [pubtables1m_structure_detr_r18.pth](https://huggingface.co/bsmock/tatr-pubtables1m-v1.0/blob/main/pubtables1m_structure_detr_r18.pth)
   - [pubtables1m_detection_detr_r18.pth](https://huggingface.co/bsmock/tatr-pubtables1m-v1.0/blob/ecadece25c0addadaa68b50cfff4a87b98b4c602/pubtables1m_detection_detr_r18.pth)

______________________________________________________________________

### Step 1: Convert XML to Predictions JSON

Once the setup is complete, you can generate the predictions.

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

*(You can change `token` to `bbox` depending on which evaluation mode you want to run, and `idcar` to whichever dataset you are evaluating).*

______________________________________________________________________

## 2. Explanation of Evaluation Metrics

The metrics in the evaluation results are derived from the framework established in the paper *"Benchmarking Table Extraction from Heterogeneous Scientific Documents."* They evaluate three specific sub-tasks: Table Detection (TD), Table Structure Recognition (TSR), and the End-to-End Extraction pipeline.

### Table Detection (TD) Metrics

These measure how well the tool found the physical location of the table on the page using bounding boxes.

- **Precision / Recall / F-score**: Standard metrics where a "correct" match is defined by an Intersection-over-Union (IoU) of > 0.5 between the predicted box and the ground truth.
- **EPrecision / ERecall / EF-score**: These are "Expected" metrics. Unlike standard metrics that use a binary "pass/fail" at a 0.5 threshold, these are stricter. They incorporate the actual Jaccard index (IoU) to reward boxes that align perfectly with the borders and penalize those that are slightly off, even if they technically "passed" the 0.5 threshold.
- **EPrecision5 / ERecall5 / EF5-score**: These represent the Expected metrics ($E\_{0.5}$) specifically calculated starting from an IoU threshold of 0.5. They are even more rigorous than standard scores because they emphasize high-precision bounding box alignment.

### Table Structure Recognition (TSR) Metrics

These evaluate if the internal "grid" (rows and columns) and the text inside the cells were captured correctly.

- **GriTS_Top (Topology)**: Measures the correctness of the table's shape—whether the tool correctly identified the number of rows, columns, and which cells span multiple rows or columns.
- **GriTS_Con (Content)**: Measures the textual accuracy within the cells, comparing the extracted strings to the ground truth using a longest common subsequence approach.
- **TEDS (Tree Edit Distance-based Similarity)**: Treats the table as an HTML tree and calculates the "edit distance" (insertions, deletions, or changes) required to transform the predicted table into the ground truth. It is sensitive to both structural and content errors.

### End-to-End Extraction (TE) Integration

The researchers propose a method to propagate detection errors into the structure score (e.g., $P\_{TSR}$, $R\_{TSR}$). This integrates both table detection and structure recognition to evaluate the full end-to-end pipeline.

______________________________________________________________________

## 3. Results

When we run the evaluation, the output displayed more detailed metrics. However, the benchmark paper's `results.csv` uses a different naming convention.

Here is exactly how we map the output to the `results.csv` format:

| results.csv Column | What it means | Output Metric |
| :--- | :--- | :--- |
| **Raw** | Table Detection F-Score | `F-score` |
| **Topology** | Structure Recognition | `GriTS_Top` |
| **Content** | Cell Content Recognition | `GriTS_Con` |
| **TEDS** | Overall Table Similarity | `TEDS` |

### Results (ICDAR)

| Metric | Benchmark results (Bbox) | GROBID + PaddlePaddle (Bbox) | best tool docling (Bbox) | Benchmark results (Token) | GROBID + PaddlePaddle (Token) | best tool docling (token) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Ground truths** | - | 156 | - | - | 156 | - |
| **Precision** | - | 0.8750 | - | - | 0.6250 | - |
| **Recall** | - | 0.1795 | - | - | 0.1282 | - |
| **F-score** | 0.16 | 0.2979 | - | - | 0.2128 | - |
| **EPrecision** | - | 0.7655 | - | - | 0.5226 | - |
| **ERecall** | - | 0.1570 | - | - | 0.1072 | - |
| **EF-score** | - | 0.2606 | - | - | 0.1779 | - |
| **EPrecision5** | - | 0.7290 | - | - | 0.4461 | - |
| **ERecall5** | - | 0.1495 | - | - | 0.0915 | - |
| **EF5-score** | - | 0.2482 | - | - | 0.1519 | - |
| **GriTS_Top** | 0.13 | 0.7827 | - | - | 0.7827 | - |
| **GriTS_Con** | 0.12 | 0.6667 | - | - | 0.6667 | - |
| **TEDS** | 0.11 | 0.6164 | - | - | 0.6164 | - |

### Results (BRGM)

| Metric | Benchmark results (Bbox) | GROBID + PaddlePaddle (Bbox) | best tool Docling (Bbox) | Benchmark results (Token) |GROBID + PaddlePaddle (Token) | best tool Docling (token) |
| :--- | :--- | :--- | :--- | :---- |  :---- |  :---- |
| **Ground truths** | 123 | 346 | 123| 123|346  | - |
| **Precision** | 0.2307 | 0.9446 | 0.8402|0.1384| 0.7011 | - |
| **Recall** |  0.1219 | 0.7399 |0.9837|0.0731| 0.5491 |-|
| **F-score** | 0.1595 | 0.8298 | 0.9063|0.0957|0.6159 |-|
| **EPrecision** |  0.1630 | 0.6112 | 0.6114| 0.08459|0.4651 |-|
| **ERecall** | 0.0861 | 0.4787 |0.7158| 0.0447|0.3643 |-|
| **EF-score** | 0.1127 | 0.5369 |0.6595|0.05849| 0.4086 |-|
| **EPrecision5** | 0.1163 | 0.4919 | 0.5341|0.0304| 0.3201 |-|
| **ERecall5** | 0.0614 | 0.3853 |0.6252|0.01610| 0.2507 |-|
| **EF5-score** | 0.0804 | 0.4321 |  0.5761|0.02106|0.2812 |-|
| **GriTS_Top** | 0.2654 | 0.7803 | 0.8233| 0.26544|0.7825 |-|
| **GriTS_Con** | 0.2055 | 0.6852 |0.7383|0.20523| 0.6891 |-|
| **TEDS** | 0.1593 | 0.6120 | 0.7385|0.1591|0.6154 |-|

### Results (Pubtables)

| Metric | Benchmark results (Bbox) | GROBID + PaddlePaddle (Bbox) | best tool docling (Bbox) | Benchmark results (Token) | GROBID + PaddlePaddle (Token) | best tool docling (token) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Ground truths** | 55990 | 55990 | 55990 | 11348 | 55990 | 11348 |
| **Precision** | 0.8281 | 0.9609 | 0.9883 | 0.7550 | 0.8899 | 0.9635 |
| **Recall** | 0.557 | 0.6399 | 0.98776 | 0.5071 | 0.5926 | 0.9609 |
| **F-score** | 0.666 | 0.7682 | 0.9880 | 0.606 | 0.7115 | 0.9622 |
| **EPrecision** | 0.736 | 0.8892 | 0.9480 | 0.5561 | 0.6816 | 0.8361 |
| **ERecall** | 0.4950 | 0.5922 | 0.9474 | 0.3735 | 0.4539 | 0.8339 |
| **EF-score** | 0.5919 | 0.7109 | 0.9477 | 0.4469 | 0.5449 | 0.8350 |
| **EPrecision5** | 0.6986 | 0.8634 | 0.9337 | 0.46705 | 0.5952 | 0.7879 |
| **ERecall5** | 0.4699 | 0.5749 | 0.9331 | 0.3137 | 0.3964 | 0.7858 |
| **EF5-score** | 0.5618 | 0.6902 | 0.9334 | 0.3753 | 0.4758 | 0.7869 |
| **GriTS_Top** | 0.7738 | 0.8811 | 0.9516 | 0.7826 | 0.8831 | 0.9582 |
| **GriTS_Con** | 0.6579 | 0.7591 | 0.8661 | 0.6709 | 0.7634 | 0.87761 |
| **TEDS** | 0.6050 | 0.7112 | 0.8584 | 0.6159 | 0.7152 | 0.8700 |

### Results (Table arxiv)

| Metric | Benchmark results (Bbox) | GROBID + PaddlePaddle (Bbox) | best tool docling (Bbox) | Benchmark results (Token) | GROBID + PaddlePaddle (Token) | best tool docling (token) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Ground truths** | 6308 | 6308 | 6308 | 8308 | 6308 | 3319 |
| **Precision** | 0.7446 | 0.8763 | 0.8401 | 0.5968 | 0.5161 | 0.6503 |
| **Recall** | 0.3028 | 0.3448 | 0.9620 | 0.2395 | 0.2031 | 0.7475 |
| **F-score** | 0.4305 | 0.4949 | 0.8969 | 0.3419 | 0.2915 | 0.6955 |
| **EPrecision** | 0.5410 | 0.6653 | 0.6513 | 0.3897 | 0.3525 | 0.4869 |
| **ERecall** | 0.2200 | 0.2618 | 0.7458 | 0.1564 | 0.1387 | 0.5597 |
| **EF-score** | 0.3128 | 0.3757 | 0.6954 | 0.2232 | 0.1990 | 0.5208 |
| **EPrecision5** | 0.4494 | 0.5834 | 0.5834 | 0.2726 | 0.2419 | 0.4003 |
| **ERecall5** | 0.1827 | 0.2296 | 0.6681 | 0.1094 | 0.0952 | 0.4602 |
| **EF5-score** | 0.2598 | 0.3295 | 0.6229 | 0.1561 | 0.1366 | 0.4282 |
| **GriTS_Top** | 0.7814 | 0.8244 | 0.7944 | 0.8025 | 0.8275 | 0.7956 |
| **GriTS_Con** | 0.6169 | 0.6260 | 0.6865 | 0.6457 | 0.6328 | 0.6971 |
| **TEDS** | 0.5353 | 0.5497 | 0.6563 | 0.5616 | 0.5556 | 0.6664 |
