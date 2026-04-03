# Evaluation metrics

## Performances and costs

### Small sample

| Model   | GPU       | Documents | Avg Runtime per Document | Total Cost (USD) | Avg. Cost per Document (USD) | Cost per million documents (USD) |
|---------|-----------|-----------|--------------------------|------------------|------------------------------|----------------------------------|
| DotsOCR | A100-40GB | 10        | 31.5s                    | 0.218562         | 0.021856                     | 21856                            |
| OlmoOCR | A100-40GB | 10        | 50s                      | 0.592682         | 0.059268                     | 59268                            |
| Docling | A100-40GB | 10        | 21s                      | 0.122770         | 0.012277                     | 12277                            |
| GROBID  | -         | 10        | 4.9s                     | N/A              | N/A                          |                                  |
| Qwen.   | A100-40GB | 10        | 292s (4:52)              | 1.583722         | 0.158372                     | 158372                           |

### PMC

| Model   | GPU       | Documents | Avg Runtime per Document | Total Runtime  | Total Cost (USD) | Avg Cost per Document |
|---------|-----------|-----------|--------------------------|----------------|------------------|-----------------------|
| DotsOCR | A100-40GB | 1943      | ~12s (estimated)         | 06:45:00       | $15              | ----------            |
| OlmoOCR | A100-40GB | 1943      | ~11s (estimated)         | 05:56:00       | $14,32           | $0.05926              |
| Docling | A100-40GB | 1943      | 7.41s                    | 04:07:00       | $6               | $0.003                |
| GROBID  | CPUs      | 1943      | 1.64s                    | 0:53:57        | N/A              | N/A                   |
| Qwen.   | A100-40GB | 1943      | -----                    | -------------- | --------         | ---------             |

## Text extraction quality comparison

### Small sample

| Metric                               | GROBID | DotsOCR | Docling | Olmocr |
|--------------------------------------|--------|---------|---------|--------|
| Avg NED (Higher is better)           | 0.7596 | 0.7231  | 0.7546  | 0.7075 |\
| Avg BLEU (Higher is better)          | 0.7957 | 0.7358  | 0.8273  | 0.7820 |
| Avg ROUGE-L (Higher is better)       | 0.8785 | 0.8490  | 0.9309  | 0.8990 |
| Avg Exact Match (Higher is better)   | 0.0    | 0.0     | 0.0     | 0.0    |
| Avg Reading Order (Higher is better) | 0.9893 | 0.9094  | 0.9989  | 0.9989 |
| Documents Evaluated                  | 10     | 10      | 10      | 10     |

### PMC

| Metric                                            | docling | grobid | grobid + predetected zones: figure, table, paratext | grobid + predetected zones: figure, table | olmocr | dotsocr | grobid + predetected zones: figure, table (with captions) |
| ------------------------------------------------- | ------- | ------ | ------------------------------------------------ | ---------------------------------------- | ------ | ------- |-----------------------------------------------------------|
| Avg NED (Higher is better)                        | 0.7716  | 0.7627 | 0.7876                | 0.8216                | 0.7847 | 0.7051  | 0.8299                                                    |
| Avg Precision (Higher is better)                  | 0.8580  | 0.8678 | 0.9178                | 0.9163                | 0.8678 | 0.8166  | 0.9216                                                    |
| Avg Recall (Higher is better)                     | 0.9037  | 0.9288 | 0.9003                | 0.9063                | 0.9321 | 0.9194  | 0.9066                                                    |
| Avg F1 (Higher is better)                         | 0.8773  | 0.8945 | 0.9079                | 0.9103                | 0.8962 | 0.8592  | 0.9130                                                    |
| Avg ROUGE-L (Higher is better)                    | 0.9035  | 0.8983 | 0.9340                | 0.9417                | 0.9131 | 0.8493  | 0.9452                                                    |
| Avg Reading Order Header Level (Higher better)    | 0.2961  | 0.5192 | 0.5937                | 0.5899                | 0.2909 | 0.0858  | 0.6002                                                    |
| Avg Reading Order paragraph Level (Higher better) | 0.6680  | 0.6800 | 0.6037                | 0.6062                | 0.5446 | 0.0858  | 0.6081                                                    |
| Avg Coverage (Higher is better)                   | 0.7852  | 0.7875 | 0.7851                | 0.8187                | 0.8139 | 0.7396  | 0.8248                                                    |
| Avg word error rate (Lower is better)             | ------  | 0.1752 | 0.1630                | 0.1487                | ------ | ------  | 0.1420                                                    |
| Avg character error rate (Lower is better)        | ------  | 0.3379 | 0.3729                | 0.3110                | ------ | ------  | 0.2952                                                    |
| Documents Evaluated                               | 1943    | 1943   | 1943                  | 1943                  | 1942   | 1943    | 1943                                                      |
| Documents Failed                                  | 0       | 0      | 0                     | 0                     | 0      | 0       | 0                                                         |
| Total Docs Found                                  | 1943    | 1943   | 1943                  | 1943                  | 1942   | 1943    | 1943                                                      |

**Column notes:**

- **grobid + predetected zones: figure, table, paratext**: GROBID with PaddleOCR predetected zones (figures, tables, and paratext: headers, footers, equations) sent via `typedAreas`
- **grobid + predetected zones: figure, table**: GROBID with post-processed zones containing only figures and tables (no paratext) sent via `typedAreas`
- **grobid + predetected zones: figure, table (with captions)**: GROBID with caption merging (distance strategy) — captions are linked to their parent figures/tables and bounding boxes are merged before sending to GROBID via `typedAreas`. Best overall results (NED 0.8299, F1 0.9130)

### Metrics

![Metrics Comparison](images/metrics_radar.png)

### Runtime Comparison

![Runtime Comparison](images/runtime_cost.png)

### Cost per 1 million documents

![Cost per 1 million documents](images/cost_per_million.png)
