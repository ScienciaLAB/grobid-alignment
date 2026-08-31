# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by sec_f1 ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobidpp | 1943 | 0.8675 | [0.8613, 0.8736] | 0.1387 |
| 2 | grobid | 1943 | 0.8560 | [0.8496, 0.8624] | 0.1440 |
| 3 | docling | 1943 | 0.8246 | [0.8154, 0.8337] | 0.2064 |
| 4 | mineru | 1940 | 0.7947 | [0.7867, 0.8027] | 0.1799 |
| 5 | dotsocr | 1943 | 0.7594 | [0.7481, 0.7706] | 0.2528 |
| 6 | olmocr | 1942 | 0.6377 | [0.6228, 0.6525] | 0.3338 |

## Descriptive statistics (mean ± 95% CI margin)

| System | sec_precision ↑ | sec_recall ↑ | sec_f1 ↑ | sec_order_tau ↑ | para_assign_acc ↑ | para_within_tau ↑ | para_precision ↑ | para_recall ↑ |
|---|---|---|---|---|---|---|---|---|
| docling | 0.858 ± 0.009 | 0.828 ± 0.011 | 0.825 ± 0.009 | 0.986 ± 0.003 | 0.980 ± 0.003 | 0.999 ± 0.001 | 0.680 ± 0.007 | 0.936 ± 0.008 |
| dotsocr | 0.916 ± 0.006 | 0.714 ± 0.013 | 0.759 ± 0.011 | 0.960 ± 0.006 | 0.987 ± 0.003 | 1.000 ± 0.000 | 0.474 ± 0.011 | 0.743 ± 0.013 |
| grobid | 0.871 ± 0.007 | 0.864 ± 0.007 | 0.856 ± 0.006 | 0.987 ± 0.002 | 0.961 ± 0.004 | 0.999 ± 0.001 | 0.846 ± 0.006 | 0.886 ± 0.005 |
| grobidpp | 0.890 ± 0.007 | 0.864 ± 0.007 | 0.868 ± 0.006 | 0.988 ± 0.002 | 0.971 ± 0.004 | 0.998 ± 0.001 | 0.881 ± 0.005 | 0.904 ± 0.005 |
| mineru | 0.822 ± 0.006 | 0.804 ± 0.010 | 0.795 ± 0.008 | 0.980 ± 0.003 | 0.987 ± 0.002 | 1.000 ± 0.000 | 0.713 ± 0.007 | 0.971 ± 0.004 |
| olmocr | 0.630 ± 0.014 | 0.701 ± 0.016 | 0.638 ± 0.015 | 0.974 ± 0.007 | 0.930 ± 0.006 | 1.000 ± 0.001 | 0.661 ± 0.007 | 0.959 ± 0.004 |

## Pairwise significance on sec_f1 (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1943 | +0.0652 | +0.257 | 5.6e-28 | 1.3e-15 | yes | docling |
| docling | grobid | 1943 | -0.0314 | -0.149 | 1.2e-10 | 0.0004 | yes | grobid |
| docling | grobidpp | 1943 | -0.0429 | -0.206 | 1.1e-18 | 2.7e-12 | yes | grobidpp |
| docling | mineru | 1940 | +0.0300 | +0.165 | 1.6e-12 | 2.2e-56 | yes | docling |
| docling | olmocr | 1942 | +0.1868 | +0.545 | 1.0e-110 | 1.3e-130 | yes | docling |
| dotsocr | grobid | 1943 | -0.0966 | -0.378 | 2.4e-57 | 1.6e-37 | yes | grobid |
| dotsocr | grobidpp | 1943 | -0.1081 | -0.425 | 4.2e-71 | 5.3e-51 | yes | grobidpp |
| dotsocr | mineru | 1940 | -0.0353 | -0.138 | 1.5e-09 | 0.5867 | no | mineru |
| dotsocr | olmocr | 1942 | +0.1218 | +0.336 | 2.6e-46 | 1.7e-54 | yes | dotsocr |
| grobid | grobidpp | 1943 | -0.0115 | -0.216 | 2.1e-20 | 2.1e-23 | yes | grobidpp |
| grobid | mineru | 1940 | +0.0614 | +0.347 | 6.4e-49 | 6.6e-49 | yes | grobid |
| grobid | olmocr | 1942 | +0.2183 | +0.662 | 3.5e-154 | 3.2e-153 | yes | grobid |
| grobidpp | mineru | 1940 | +0.0729 | +0.426 | 3.2e-71 | 1.2e-71 | yes | grobidpp |
| grobidpp | olmocr | 1942 | +0.2298 | +0.692 | 5.4e-166 | 2.8e-168 | yes | grobidpp |
| mineru | olmocr | 1939 | +0.1570 | +0.458 | 3.1e-81 | 1.4e-57 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
