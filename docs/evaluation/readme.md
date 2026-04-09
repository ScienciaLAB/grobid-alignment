# Evaluation metrics

## Performances and costs

### PMC (Bioinformatics)

| Model   | GPU       | Documents | Avg Runtime per Document | Total Runtime  | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|----------------|------------------|------------------------------|----------------------------------|
| DotsOCR | A100-40GB | 1943      | ~12s (estimated)         | 06:45:00       | $15              | $0.0077                      | $7700                            |
| OlmoOCR | A100-40GB | 1943      | ~11s (estimated)         | 05:56:00       | $14,32           | $0.0073                      | $7300                            |
| Docling | A100-40GB | 1943      | 7.41s                    | 04:07:00       | $6               | $0.0030                      | $3000                            |
| GROBID  | CPUs      | 1943      | 1.64s                    | 0:53:57        | N/A              |                              |                                  |
| Qwen.   | A100-40GB | 1943      | -----                    | -------------- | --------         |                              |                                  |

### PMC (Computer Science)

| Model   | GPU       | Documents | Avg Runtime per Document | Total Runtime | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|---------------|------------------|------------------------------|----------------------------------|
| DotsOCR | A100-40GB | TBC       |                          |               |                  |                              |                                  |
| OlmoOCR | A100-40GB | TBC       |                          |               |                  |                              |                                  |
| Docling | A100-40GB | TBC       |                          |               |                  |                              |                                  |
| GROBID  | CPUs      | TBC       |                          |               |                  |                              |                                  |
| Qwen.   | A100-40GB | TBC       |                          |               |                  |                              |                                  |

### Small sample

| Model   | GPU       | Documents | Avg Runtime per Document | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|------------------|------------------------------|----------------------------------|
| DotsOCR | A100-40GB | 10        | 31.5s                    | 0.218562         | 0.021856                     | 21856                            |
| OlmoOCR | A100-40GB | 10        | 50s                      | 0.592682         | 0.059268                     | 59268                            |
| Docling | A100-40GB | 10        | 21s                      | 0.122770         | 0.012277                     | 12277                            |
| GROBID  | -         | 10        | 4.9s                     | N/A              | N/A                          |                                  |
| Qwen.   | A100-40GB | 10        | 292s (4:52)              | 1.583722         | 0.158372                     | 158372                           |

## Text extraction quality comparison

### PMC (Bioinformatics)

| Metric                                            | docling | grobid | grobid + ignore areas | grobid - ignore areas | olmocr | dotsocr | grobid caption merged | grobid v0.8.2 |
|---------------------------------------------------|---------|--------|-----------------------|-----------------------|--------|---------|----------------------|---------------|
| Avg NED (Higher is better)                        | 0.7716  | 0.7627 | 0.7876                | 0.8216                | 0.7847 | 0.7051  | 0.8299               | 0.8159        |
| Avg Precision (Higher is better)                  | 0.8580  | 0.8678 | 0.9178                | 0.9163                | 0.8678 | 0.8166  | 0.9216               | 0.8824        |
| Avg Recall (Higher is better)                     | 0.9037  | 0.9288 | 0.9003                | 0.9063                | 0.9321 | 0.9194  | 0.9066               | 0.9229        |
| Avg F1 (Higher is better)                         | 0.8773  | 0.8945 | 0.9079                | 0.9103                | 0.8962 | 0.8592  | 0.9130               | 0.9006        |
| Avg ROUGE-L (Higher is better)                    | 0.9035  | 0.8983 | 0.9340                | 0.9417                | 0.9131 | 0.8493  | 0.9452               | 0.9282        |
| Avg Reading Order Header Level (Higher better)    | 0.2961  | 0.5192 | 0.5937                | 0.5899                | 0.2909 | 0.0858  | 0.6002               | 0.4484        |
| Avg Reading Order paragraph Level (Higher better) | 0.6680  | 0.6800 | 0.6037                | 0.6062                | 0.5446 | 0.0858  | 0.6081               | 0.6725        |
| Avg Coverage (Higher is better)                   | 0.7852  | 0.7875 | 0.7851                | 0.8187                | 0.8139 | 0.7396  | 0.8248               | 0.8332        |
| Avg word error rate (Lower is better)             | ------  | 0.1752 | 0.1630                | 0.1487                | ------ | ------  | 0.1420               | 0.1898        |
| Avg character error rate (Lower is better)        | ------  | 0.3379 | 0.3729                | 0.3110                | ------ | ------  | 0.2952               | 0.3307        |
| Documents Evaluated                               | 1943    | 1943   | 1943                  | 1943                  | 1942   | 1943    | 1943                 | 1943          |
| Documents Failed                                  | 0       | 0      | 0                     | 0                     | 0      | 0       | 0                    | 0             |

### PMC (Computer Science)

| Metric | docling | grobid | grobid + predetected zones: figure, table (caption merged, threshold) | grobid + predetected zones: figure, table (caption merged, distance) | olmocr | dotsocr | grobid v0.8.2 |
|---|---|---|---|---|---|---|--- |
| Avg NED (Higher is better) | 0.6129 | 0.6615 | 0.6838 | 0.6836 | 0.6952 | TBC | 0.6653 |
| Avg Precision (Higher is better) | 0.8765 | 0.8904 | 0.9344 | 0.9344 | 0.856 | TBC | 0.8934|
| Avg Recall (Higher is better) | 0.8978 |  0.909 | 0.8952 | 0.8947 | 0.9183 | TBC | 0.9105|
| Avg F1 (Higher is better) | 0.8831 | 0.8965 | 0.9120 | 0.9118 | 0.883 | TBC | 0.8991 |
| Avg ROUGE-L (Higher is better) | 0.8272 | 0.8444 | 0.8574 | 0.8574 | 0.9019 | TBC | 0.8474 |
| Avg Reading Order Header Level (Higher better) | 0.4341 | 0.4414 | 0.6709 | 0.6705 | -0.4301 | TBC |0.4436 |
| Avg Reading Order paragraph Level (Higher better) | 0.6383 | 0.637 | 0.6288 | 0.6286 |  0.0809 | TBC |0.6488 |
| Avg Coverage (Higher is better) | 0.6775 | 0.7344 | 0.7365 | 0.7357 | 0.7338 | TBC | 0.7377 |
| Avg word error rate (Lower is better) | 0.4379 | 0.4034 | 0.3590 | 0.3587 | 0.2506 | TBC | 0.398 |
| Avg character error rate (Lower is better) | 0.7261 | 0.6562 | 0.6049 | 0.6048 | 0.5643 | TBC | 0.6521|
| Documents Evaluated | 2595 | 2595 | 2595 | 2595 | 2595 | TBC | 2595 |
| Documents Failed | 0 | 0 | 0 | 0 | 0 | TBC | 0 |

### Small sample

| Metric                               | GROBID | DotsOCR | Docling | Olmocr |
|--------------------------------------|--------|---------|---------|--------|
| Avg NED (Higher is better)           | 0.7596 | 0.7231  | 0.7546  | 0.7075 |
| Avg BLEU (Higher is better)          | 0.7957 | 0.7358  | 0.8273  | 0.7820 |
| Avg ROUGE-L (Higher is better)       | 0.8785 | 0.8490  | 0.9309  | 0.8990 |
| Avg Exact Match (Higher is better)   | 0.0    | 0.0     | 0.0     | 0.0    |
| Avg Reading Order (Higher is better) | 0.9893 | 0.9094  | 0.9989  | 0.9989 |
| Documents Evaluated                  | 10     | 10      | 10      | 10     |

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

### Metrics

![Metrics Comparison](images/metrics_radar.png)

### Runtime Comparison

![Runtime Comparison](images/runtime_cost.png)

### Cost per 1 million documents

![Cost per 1 million documents](images/cost_per_million.png)
