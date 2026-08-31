# Statistical significance — pmc_CS_2595

Systems compared: docling, dotsocr, grobid, grobid_pp_distance, grobid_pp_threshold, mineru, mineru_norm, olmocr

## Ranking by normalized_similarity ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobid_pp_threshold | 2595 | 0.6838 | [0.6765, 0.6911] | 0.1908 |
| 2 | grobid_pp_distance | 2595 | 0.6836 | [0.6763, 0.6910] | 0.1907 |
| 3 | grobid | 2595 | 0.6615 | [0.6541, 0.6688] | 0.1914 |
| 4 | docling | 2595 | 0.6129 | [0.6058, 0.6200] | 0.1848 |
| 5 | mineru_norm | 2582 | 0.6056 | [0.5986, 0.6126] | 0.1815 |
| 6 | olmocr | 2595 | 0.5657 | [0.5581, 0.5734] | 0.1990 |
| 7 | dotsocr | 2595 | 0.5406 | [0.5312, 0.5499] | 0.2435 |
| 8 | mineru | 2582 | 0.4343 | [0.4270, 0.4417] | 0.1905 |

## Descriptive statistics (mean ± 95% CI margin)

| System | normalized_similarity ↑ | rouge_l ↑ | header_re_order ↑ | paragraph_re_order ↑ | wer ↓ | cer ↓ |
|---|---|---|---|---|---|---|
| docling | 0.613 ± 0.007 | 0.827 ± 0.004 | 0.434 ± 0.017 | 0.638 ± 0.009 | 0.438 ± 0.010 | 0.726 ± 0.011 |
| dotsocr | 0.541 ± 0.009 | 0.760 ± 0.006 | 0.223 ± 0.016 | 0.599 ± 0.008 | 0.547 ± 0.013 | 0.740 ± 0.012 |
| grobid | 0.661 ± 0.007 | 0.844 ± 0.005 | 0.441 ± 0.017 | 0.637 ± 0.008 | 0.403 ± 0.010 | 0.656 ± 0.012 |
| grobid_pp_distance | 0.684 ± 0.007 | 0.857 ± 0.005 | 0.670 ± 0.015 | 0.629 ± 0.009 | 0.359 ± 0.010 | 0.605 ± 0.012 |
| grobid_pp_threshold | 0.684 ± 0.007 | 0.857 ± 0.005 | 0.671 ± 0.015 | 0.629 ± 0.009 | 0.359 ± 0.010 | 0.605 ± 0.012 |
| mineru | 0.434 ± 0.007 | 0.811 ± 0.004 | 0.259 ± 0.017 | 0.591 ± 0.011 | 0.603 ± 0.010 | 0.913 ± 0.007 |
| mineru_norm | 0.606 ± 0.007 | 0.840 ± 0.004 | 0.261 ± 0.017 | 0.601 ± 0.011 | 0.390 ± 0.008 | 0.736 ± 0.010 |
| olmocr | 0.566 ± 0.008 | 0.776 ± 0.004 | 0.410 ± 0.014 | 0.589 ± 0.009 | 0.543 ± 0.010 | 0.799 ± 0.010 |

## Pairwise significance on normalized_similarity (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 2595 | +0.0724 | +0.296 | 1.6e-48 | 1.3e-41 | yes | docling |
| docling | grobid | 2595 | -0.0486 | -0.304 | 6.0e-51 | 6.1e-119 | yes | grobid |
| docling | grobid_pp_distance | 2595 | -0.0707 | -0.446 | 4.9e-103 | 1.3e-201 | yes | grobid_pp_distance |
| docling | grobid_pp_threshold | 2595 | -0.0709 | -0.447 | 1.1e-103 | 1.7e-203 | yes | grobid_pp_threshold |
| docling | mineru | 2582 | +0.1785 | +0.974 | <1e-300 | <1e-300 | yes | docling |
| docling | mineru_norm | 2582 | +0.0073 | +0.051 | 0.0192 | 0.2833 | no | docling |
| docling | olmocr | 2595 | +0.0472 | +0.238 | 4.4e-32 | 2.3e-32 | yes | docling |
| dotsocr | grobid | 2595 | -0.1209 | -0.466 | 1.1e-111 | 1.6e-109 | yes | grobid |
| dotsocr | grobid_pp_distance | 2595 | -0.1431 | -0.549 | 1.8e-149 | 8.4e-146 | yes | grobid_pp_distance |
| dotsocr | grobid_pp_threshold | 2595 | -0.1432 | -0.550 | 7.1e-150 | 4.3e-146 | yes | grobid_pp_threshold |
| dotsocr | mineru | 2582 | +0.1069 | +0.416 | 2.4e-90 | 6.3e-84 | yes | dotsocr |
| dotsocr | mineru_norm | 2582 | -0.0648 | -0.268 | 7.0e-40 | 3.9e-33 | yes | mineru_norm |
| dotsocr | olmocr | 2595 | -0.0252 | -0.101 | 8.0e-07 | 0.0002 | yes | olmocr |
| grobid | grobid_pp_distance | 2595 | -0.0222 | -0.224 | 9.5e-29 | 3.1e-83 | yes | grobid_pp_distance |
| grobid | grobid_pp_threshold | 2595 | -0.0223 | -0.226 | 4.3e-29 | 6.1e-85 | yes | grobid_pp_threshold |
| grobid | mineru | 2582 | +0.2271 | +1.100 | <1e-300 | <1e-300 | yes | grobid |
| grobid | mineru_norm | 2582 | +0.0559 | +0.327 | 5.3e-58 | 4.4e-100 | yes | grobid |
| grobid | olmocr | 2595 | +0.0958 | +0.452 | 1.1e-105 | 5.4e-120 | yes | grobid |
| grobid_pp_distance | grobid_pp_threshold | 2595 | -0.0002 | -0.024 | 0.2222 | 0.8592 | no | grobid_pp_threshold |
| grobid_pp_distance | mineru | 2582 | +0.2493 | +1.204 | <1e-300 | <1e-300 | yes | grobid_pp_distance |
| grobid_pp_distance | mineru_norm | 2582 | +0.0780 | +0.467 | 1.1e-111 | 5.2e-174 | yes | grobid_pp_distance |
| grobid_pp_distance | olmocr | 2595 | +0.1179 | +0.551 | 3.0e-150 | 1.2e-165 | yes | grobid_pp_distance |
| grobid_pp_threshold | mineru | 2582 | +0.2494 | +1.206 | <1e-300 | <1e-300 | yes | grobid_pp_threshold |
| grobid_pp_threshold | mineru_norm | 2582 | +0.0782 | +0.469 | 3.1e-112 | 5.1e-175 | yes | grobid_pp_threshold |
| grobid_pp_threshold | olmocr | 2595 | +0.1181 | +0.551 | 2.2e-150 | 8.8e-166 | yes | grobid_pp_threshold |
| mineru | mineru_norm | 2579 | -0.1712 | -1.184 | <1e-300 | <1e-300 | yes | mineru_norm |
| mineru | olmocr | 2582 | -0.1312 | -0.621 | 8.6e-184 | 1.5e-168 | yes | olmocr |
| mineru_norm | olmocr | 2582 | +0.0402 | +0.215 | 1.1e-26 | 2.0e-30 | yes | mineru_norm |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
