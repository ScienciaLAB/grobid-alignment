# Statistical significance — pmc_CS_2595

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by normalized_similarity ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | dotsocr | 2595 | 0.9502 | [0.9463, 0.9541] | 0.1022 |
| 2 | grobidpp | 2595 | 0.9392 | [0.9345, 0.9439] | 0.1228 |
| 3 | grobid | 2595 | 0.9267 | [0.9220, 0.9314] | 0.1232 |
| 4 | olmocr | 2595 | 0.9259 | [0.9224, 0.9294] | 0.0911 |
| 5 | mineru | 2594 | 0.8692 | [0.8644, 0.8740] | 0.1242 |
| 6 | docling | 2595 | 0.7710 | [0.7647, 0.7773] | 0.1633 |

## Descriptive statistics (mean ± 95% CI margin)

| System | normalized_similarity ↑ | rouge_l ↑ | header_re_order ↑ | paragraph_re_order ↑ | wer ↓ | cer ↓ |
|---|---|---|---|---|---|---|
| docling | 0.771 ± 0.006 | 0.848 ± 0.005 | 0.429 ± 0.016 | 0.431 ± 0.009 | 0.371 ± 0.011 | 0.320 ± 0.010 |
| dotsocr | 0.950 ± 0.004 | 0.968 ± 0.003 | 0.714 ± 0.015 | 0.518 ± 0.010 | 0.059 ± 0.005 | 0.057 ± 0.005 |
| grobid | 0.927 ± 0.005 | 0.937 ± 0.004 | 0.434 ± 0.020 | 0.625 ± 0.008 | 0.121 ± 0.005 | 0.075 ± 0.005 |
| grobidpp | 0.939 ± 0.005 | 0.945 ± 0.004 | 0.469 ± 0.020 | 0.630 ± 0.008 | 0.105 ± 0.005 | 0.061 ± 0.005 |
| mineru | 0.869 ± 0.005 | 0.910 ± 0.004 | 0.561 ± 0.015 | 0.463 ± 0.009 | 0.200 ± 0.007 | 0.165 ± 0.007 |
| olmocr | 0.926 ± 0.004 | 0.953 ± 0.003 | 0.550 ± 0.014 | 0.434 ± 0.009 | 0.086 ± 0.004 | 0.080 ± 0.004 |

## Pairwise significance on normalized_similarity (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 2595 | -0.1792 | -1.049 | <1e-300 | <1e-300 | yes | dotsocr |
| docling | grobid | 2595 | -0.1557 | -0.792 | 2.1e-275 | 7.3e-259 | yes | grobid |
| docling | grobidpp | 2595 | -0.1682 | -0.856 | <1e-300 | 1.9e-288 | yes | grobidpp |
| docling | mineru | 2594 | -0.0983 | -0.892 | <1e-300 | <1e-300 | yes | mineru |
| docling | olmocr | 2595 | -0.1549 | -0.932 | <1e-300 | 1.9e-275 | yes | olmocr |
| dotsocr | grobid | 2595 | +0.0235 | +0.181 | 2.1e-19 | 9.9e-86 | yes | dotsocr |
| dotsocr | grobidpp | 2595 | +0.0110 | +0.086 | 2.7e-05 | 1.9e-25 | yes | dotsocr |
| dotsocr | mineru | 2594 | +0.0810 | +0.658 | 9.6e-204 | 7.1e-198 | yes | dotsocr |
| dotsocr | olmocr | 2595 | +0.0243 | +0.289 | 1.6e-46 | 6.9e-128 | yes | dotsocr |
| grobid | grobidpp | 2595 | -0.0125 | -0.409 | 1.6e-88 | 1.9e-160 | yes | grobidpp |
| grobid | mineru | 2594 | +0.0575 | +0.362 | 1.1e-70 | 4.3e-123 | yes | grobid |
| grobid | olmocr | 2595 | +0.0008 | +0.006 | 0.7529 | 6.1e-28 | yes | grobid |
| grobidpp | mineru | 2594 | +0.0700 | +0.441 | 1.6e-101 | 5.3e-173 | yes | grobidpp |
| grobidpp | olmocr | 2595 | +0.0133 | +0.101 | 8.2e-07 | 2.6e-104 | yes | grobidpp |
| mineru | olmocr | 2594 | -0.0567 | -0.501 | 2.0e-127 | 1.2e-120 | yes | olmocr |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
