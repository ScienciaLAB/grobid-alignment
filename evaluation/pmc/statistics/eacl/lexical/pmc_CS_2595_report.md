# Statistical significance — pmc_CS_2595

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by normalized_similarity ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobidpp | 2595 | 0.9105 | [0.9059, 0.9151] | 0.1197 |
| 2 | grobid | 2595 | 0.8985 | [0.8939, 0.9032] | 0.1205 |
| 3 | mineru | 2584 | 0.7751 | [0.7704, 0.7798] | 0.1225 |
| 4 | docling | 2585 | 0.7526 | [0.7464, 0.7588] | 0.1597 |
| 5 | olmocr | 2582 | 0.6536 | [0.6479, 0.6594] | 0.1493 |
| 6 | dotsocr | 2586 | 0.6262 | [0.6171, 0.6352] | 0.2345 |

## Descriptive statistics (mean ± 95% CI margin)

| System | normalized_similarity ↑ | rouge_l ↑ | header_re_order ↑ | paragraph_re_order ↑ | wer ↓ | cer ↓ |
|---|---|---|---|---|---|---|
| docling | 0.753 ± 0.006 | 0.827 ± 0.004 | 0.434 ± 0.017 | 0.638 ± 0.009 | 0.418 ± 0.010 | 0.343 ± 0.010 |
| dotsocr | 0.626 ± 0.009 | 0.760 ± 0.006 | 0.223 ± 0.016 | 0.599 ± 0.008 | 0.484 ± 0.011 | 0.414 ± 0.011 |
| grobid | 0.898 ± 0.005 | 0.931 ± 0.004 | 0.619 ± 0.019 | 0.676 ± 0.008 | 0.168 ± 0.005 | 0.105 ± 0.005 |
| grobidpp | 0.910 ± 0.005 | 0.940 ± 0.004 | 0.657 ± 0.019 | 0.691 ± 0.008 | 0.153 ± 0.005 | 0.091 ± 0.005 |
| mineru | 0.775 ± 0.005 | 0.840 ± 0.004 | 0.261 ± 0.017 | 0.601 ± 0.011 | 0.368 ± 0.007 | 0.291 ± 0.007 |
| olmocr | 0.654 ± 0.006 | 0.776 ± 0.004 | 0.410 ± 0.014 | 0.589 ± 0.009 | 0.534 ± 0.009 | 0.496 ± 0.010 |

## Pairwise significance on normalized_similarity (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 2582 | +0.1266 | +0.447 | 1.3e-103 | 3.1e-88 | yes | docling |
| docling | grobid | 2585 | -0.1458 | -0.758 | 4.9e-256 | 9.8e-241 | yes | grobid |
| docling | grobidpp | 2585 | -0.1577 | -0.820 | 5.0e-290 | 1.2e-270 | yes | grobidpp |
| docling | mineru | 2582 | -0.0223 | -0.197 | 7.2e-23 | 6.2e-39 | yes | mineru |
| docling | olmocr | 2580 | +0.0991 | +0.506 | 3.3e-129 | 7.1e-125 | yes | docling |
| dotsocr | grobid | 2586 | -0.2724 | -1.048 | <1e-300 | <1e-300 | yes | grobid |
| dotsocr | grobidpp | 2586 | -0.2843 | -1.077 | <1e-300 | <1e-300 | yes | grobidpp |
| dotsocr | mineru | 2582 | -0.1491 | -0.557 | 4.3e-153 | 5.1e-113 | yes | mineru |
| dotsocr | olmocr | 2581 | -0.0272 | -0.102 | 2.3e-07 | 0.0001 | yes | olmocr |
| grobid | grobidpp | 2595 | -0.0120 | -0.403 | 1.6e-86 | 4.6e-159 | yes | grobidpp |
| grobid | mineru | 2584 | +0.1234 | +0.826 | 7.0e-293 | 2.0e-305 | yes | grobid |
| grobid | olmocr | 2582 | +0.2448 | +1.386 | <1e-300 | <1e-300 | yes | grobid |
| grobidpp | mineru | 2584 | +0.1353 | +0.908 | <1e-300 | <1e-300 | yes | grobidpp |
| grobidpp | olmocr | 2582 | +0.2567 | +1.438 | <1e-300 | <1e-300 | yes | grobidpp |
| mineru | olmocr | 2579 | +0.1214 | +0.731 | 2.4e-241 | 6.1e-207 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
