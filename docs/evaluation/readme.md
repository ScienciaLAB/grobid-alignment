# Evaluation metrics

## Overview

This evaluation compares document parsing models across two PMC datasets: **Bioinformatics** (1,943 documents) and **Material Science** (2,595 documents).

**Models evaluated:**

- **dots.ocr** (A100-40GB)
- **olmOCR** (A100-40GB)
- **Docling** (A100-40GB)
- **Grobid v0.8.2** (CPU)
- **Grobid dev v0.8.3-SNAPSHOT** (CPU)

## Performances and costs

### PMC (Bioinformatics)

| Model   | GPU       | Documents | Avg Runtime per Document | Total Runtime  | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|----------------|------------------|------------------------------|----------------------------------|
| dots.ocr | A100-40GB | 1943      | ~12s (estimated)         | 06:45:00       | $25.84           | $0.0133                      | $13,300                            |
| olmOCR  | A100-40GB | 1943      | ~11s (estimated)         | 05:56:00       | $21.46           | $0.01105                      | $11,050.00                            |
| Docling | A100-40GB | 1943      | 7.41s                    | 04:07:00       | $6               | $0.00309                      | $3,090.00                            |
| Grobid  | CPU(15 cores)      | 1943      | 1.64s                    | 0:53:57        | $0.813               | $0.000419                            | $419                                |

### PMC (Material science)

| Model   | GPU       | Documents | Avg Runtime per Document | Total Runtime | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|---------------|------------------|------------------------------|----------------------------------|
| dots.ocr | A100-40GB | 2595      | 14.96 seconds            | 10:47:11      | $36.24           | $0.01397                     | $13,971.10                       |
| olmOCR | A100-40GB | 2595      | 13.54 seconds            | 09:45:23      | $33.27           | $0.01282                     | $12,823.12                       |
| Docling | A100-40GB | 2595      | 6.96 seconds             | 05:01:00      | $9.46            | $0.00365                     | $3,645.47                        |
| Grobid  | CPU(15 cores)      | 2595      | 1.96 seconds             | 01:24:44      | $1.299                | $0.000501                            | $501                                |

### Small sample

| Model   | GPU       | Documents | Avg Runtime per Document | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|------------------|------------------------------|----------------------------------|
| dots.ocr | A100-40GB | 10        | 31.5s                    | 0.218562         | 0.021856                     | 21856                            |
| olmOCR | A100-40GB | 10        | 50s                      | 0.592682         | 0.059268                     | 59268                            |
| Docling | A100-40GB | 10        | 21s                      | 0.122770         | 0.012277                     | 12277                            |
| Grobid  | -         | 10        | 4.9s                     | N/A              | N/A                          |                                  |
| Qwen.   | A100-40GB | 10        | 292s (4:52)              | 1.583722         | 0.158372                     | 158372                           |

### Cost & Runtime Visualization

<div align="center">

| Runtime Comparison | Total Cost | Cost per 1 million documents |
|:------------------:|:----------:|:---------------:|
| ![Runtime](images/runtime_comparison.png) | ![Cost](images/cost_comparison.png) | ![Cost per Million](images/cost_per_million.png) |

</div>

## Text extraction quality comparison

### PMC (Bioinformatics)

| Metric                                            | Docling | olmOCR | dots.ocr | Grobid v0.8.2 | Grobid dev | Grobid dev + predetected zones: figure, table, paratext| Grobid dev + predetected zones: figure, table  | Grobid dev + predetected zones: figure, table (caption merged, threshold) |
|---------------------------------------------------|---------|--------|---------|---------------|------------|---------------------------|---------------------------|---------------------------|
| Avg normalized similarity (Higher is better)                        | 0.7942  | 0.7806 | 0.7151  | 0.8159        | 0.8222     | 0.7853                    | 0.8217                    | 0.8300                    |
| Avg Token levelPrecision (Higher is better)                  | 0.8788  | 0.8159 | 0.8619  | 0.8824        | 0.8817     | 0.9017                    | 0.8993                    | 0.9059                    |
| Avg Token level Recall (Higher is better)                     | 0.903  | 0.9189 | 0.9173  | 0.9229        | 0.9251     |  0.917                    | 0.9246                    | 0.9229                   |
| Avg Token level F1 (Higher is better)                         | 0.8886  | 0.8561 | 0.8853  | 0.9006        | 0.9013     | 0.9083                    | 0.9108                    | 0.9134                    |
| Avg ROUGE-L (Higher is better)                    | 0.9105  | 0.8906 | 0.8656  | 0.9282        | 0.9306     | 0.9247                    | 0.9297                    | 0.9359                   |
| Avg Reading Order Header Level (Higher better)    | 0.4241  | 0.1747 | 0.2073  | 0.4484        | 0.4246     | 0.569                    | 0.5702                    | 0.5755                    |
| Avg Reading Order paragraph Level (Higher better) | 0.6264  | 0.4427 | 0.6401  | 0.6725        | 0.6846     | 0.6781                    | 0.6817                    | 0.6839                    |
| Avg Coverage (Higher is better)                   |   0.8087 | 0.8275 | 0.7396  | 0.8332        |  0.8416     | 0.804                    | 0.8458                    | 0.8471                    |
| Avg word error rate (Lower is better)             | 0.1995  | 0.2747 | 0.3418  | 0.1898        |  0.1847     | 0.1951                    | 0.1873                    | 0.1735               |
| Avg character error rate (Lower is better)        | 0.3465  | 0.4163 | 0.4726  | 0.3307        |  0.3198     | 0.3873                    | 0.3232                    | 0.3039                   |
| Documents Evaluated                               | 1943    | 1942   | 1943    | 1943          | 1943       | 1943                      | 1943                      | 1943                      |
| Documents Failed                                  | 0       | 1     | 0       | 0             | 0          | 0                         | 0                         | 0                         |

### PMC (Material science)

| Metric                                            | Docling | olmOCR  | dots.ocr | Grobid v0.8.2 | Grobid dev | Grobid dev + predetected zones: figure, table, paratext | Grobid dev + predetected zones: figure, table| Grobid dev + predetected zones: figure, table (caption merged, threshold) | Grobid dev + predetected zones: figure, table (caption merged, distance) |
|---------------------------------------------------|---------|---------|---------|---------------|------------|------|-----|---------------------------------------------------------------------------|--------------------------------------------------------------------------|
| Avg normalized similarity (Higher is better)                        | 0.6129  | 0.5657  | 0.5406     | 0.6653     | 0.6615 | TBC  | TBC   | 0.6838                                                                    | 0.6836                                                                   |
| Avg Token level Precision (Higher is better)                  | 0.8765  |  0.6391   | 0.8262     | 0.8934        | 0.8904  | TBC | TBC  | 0.9344                                                                    | 0.9344                                                                   |
| Avg Token level Recall (Higher is better)                     | 0.8978  |  0.8967  | 0.8933     | 0.9105        | 0.909 | TBC | TBC    | 0.8952                                                                    | 0.8947                                                                   |
| Avg Token level F1 (Higher is better)                         | 0.8831  | 0.7369   | 0.8514     | 0.8991        | 0.8965  | TBC | TBC  | 0.9120                                                                    | 0.9118                                                                   |
| Avg ROUGE-L (Higher is better)                    | 0.8272  | 0.7763  | 0.7599    | 0.8474        | 0.8444  | TBC | TBC   | 0.8574                                                                    | 0.8574                                                                   |
| Avg Reading Order Header Level (Higher better)    | 0.4341  | 0.4101 | 0.2231     | 0.4436        | 0.4414  | TBC | TBC   | 0.6709                                                                    | 0.6705                                                                   |
| Avg Reading Order paragraph Level (Higher better) | 0.6383  | 0.5892  |  0.5992     | 0.6488        | 0.637   | TBC | TBC  | 0.6288                                                                    | 0.6286                                                                   |
| Avg Coverage (Higher is better)                   | 0.6775  | 0.6595  | 0.5618    | 0.7377        | 0.7344 | TBC  | TBC  | 0.7365                                                                    | 0.7357                                                                   |
| Avg word error rate (Lower is better)             | 0.4379  | 0.5435  | 0.5468     | 0.398         | 0.4034 | TBC | TBC   | 0.3590                                                                    | 0.3587                                                                   |
| Avg character error rate (Lower is better)        | 0.7261  | 0.7987  | 0.7398    | 0.6521        | 0.6562  | TBC | TBC  | 0.6049                                                                    | 0.6048                                                                   |
| Documents Evaluated                               | 2595    | 2595    | 2595     | 2595          | 2595   | TBC  | TBC  | 2595                                                                      | 2595                                                                     |
| Documents Failed                                  | 0       | 0       | 0     | 0             | 0    | TBC | TBC     | 0                                                                         | 0                                                                        |

### Small sample

| Metric                               | Docling | dots.ocr | Grobid | olmOCR |
|--------------------------------------|---------|---------|--------|--------|
| Avg normalized similarity (Higher is better)           | 0.7546  | 0.7231  | 0.7596 | 0.7075 |
| Avg BLEU (Higher is better)          | 0.8273  | 0.7358  | 0.7957 | 0.7820 |
| Avg ROUGE-L (Higher is better)       | 0.9309  | 0.8490  | 0.8785 | 0.8990 |
| Avg Exact Match (Higher is better)   | 0.0     | 0.0     | 0.0    | 0.0    |
| Avg Reading Order (Higher is better) | 0.9989  | 0.9094  | 0.9893 | 0.9989 |
| Documents Evaluated                  | 10      | 10      | 10     | 10     |

### Quality Metrics Visualization

<div align="center">

#### PMC Bioinformatics

| Radar Chart | Metric Comparison |
|:-----------:|:-----------------:|
| ![Radar Bio](images/radar_bio.png) | ![Metrics Bio](images/metrics_bar_bio.png) |

#### PMC Material Science

| Radar Chart | Metric Comparison |
|:-----------:|:-----------------:|
| ![Radar Mat](images/radar_mat.png) | ![Metrics Mat](images/metrics_bar_mat.png) |

</div>

### Grobid Version Comparison (v0.8.2 vs dev)

#### Radar Comparison

<div align="center">

| PMC Bioinformatics | PMC Material Science |
|:------------------:|:--------------------:|
| ![Grobid Radar Bio](images/grobid_radar_bio.png) | ![Grobid Radar Mat](images/grobid_radar_mat.png) |

</div>
**Data Alignment and Naming Challenges:**

- During the evaluation phase, we encountered problems between the naming conventions of the predicted files (generated
  from PDFs) and the Ground Truth (XML) files. This resulted in an alignment challenge where corresponding files could
  not be automatically paired by standard filename matching.
- Format Inconsistencies: Variations in separators (. vs \_) and prefixes (PMC123 vs 123).
- Divergent IDs: Many PDFs used Publisher IDs (e.g: nanomaterials-05...) while XMLs used PMC IDs (e.g: 6027332), making
  automatic matching impossible without an external index.
- We implemented a normalization script to strip non-alphanumeric characters and prefixes, allowing us to align files
  with matching content strings.
- Successfully Mapped Evaluated: 443 unmatched: 2,181 (Due to divergent naming conventions)
