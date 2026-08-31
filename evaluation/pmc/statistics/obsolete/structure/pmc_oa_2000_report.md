# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobid_pp, mineru_norm, olmocr

## Ranking by sec_f1 ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobid_pp | 1943 | 0.8293 | [0.8229, 0.8358] | 0.1452 |
| 2 | grobid | 1943 | 0.8255 | [0.8191, 0.8319] | 0.1445 |
| 3 | docling | 1943 | 0.8246 | [0.8154, 0.8337] | 0.2064 |
| 4 | mineru_norm | 1940 | 0.7947 | [0.7867, 0.8027] | 0.1799 |
| 5 | dotsocr | 1943 | 0.7594 | [0.7481, 0.7706] | 0.2528 |
| 6 | olmocr | 1942 | 0.6377 | [0.6228, 0.6525] | 0.3338 |

## Descriptive statistics (mean ± 95% CI margin)

| System | sec_precision ↑ | sec_recall ↑ | sec_f1 ↑ | sec_order_tau ↑ | para_assign_acc ↑ | para_within_tau ↑ | para_precision ↑ | para_recall ↑ |
|---|---|---|---|---|---|---|---|---|
| docling | 0.858 ± 0.009 | 0.828 ± 0.011 | 0.825 ± 0.009 | 0.986 ± 0.003 | 0.980 ± 0.003 | 0.999 ± 0.001 | 0.680 ± 0.007 | 0.936 ± 0.008 |
| dotsocr | 0.916 ± 0.006 | 0.714 ± 0.013 | 0.759 ± 0.011 | 0.960 ± 0.006 | 0.987 ± 0.003 | 1.000 ± 0.000 | 0.474 ± 0.011 | 0.743 ± 0.013 |
| grobid | 0.896 ± 0.006 | 0.785 ± 0.007 | 0.826 ± 0.006 | 0.987 ± 0.002 | 0.972 ± 0.003 | 0.999 ± 0.001 | 0.846 ± 0.006 | 0.887 ± 0.005 |
| grobid_pp | 0.900 ± 0.007 | 0.787 ± 0.007 | 0.829 ± 0.006 | 0.997 ± 0.001 | 0.967 ± 0.004 | 0.999 ± 0.001 | 0.856 ± 0.006 | 0.840 ± 0.005 |
| mineru_norm | 0.822 ± 0.006 | 0.804 ± 0.010 | 0.795 ± 0.008 | 0.980 ± 0.003 | 0.987 ± 0.002 | 1.000 ± 0.000 | 0.713 ± 0.007 | 0.971 ± 0.004 |
| olmocr | 0.630 ± 0.014 | 0.701 ± 0.016 | 0.638 ± 0.015 | 0.974 ± 0.007 | 0.930 ± 0.006 | 1.000 ± 0.001 | 0.661 ± 0.007 | 0.959 ± 0.004 |

## Pairwise significance on sec_f1 (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1943 | +0.0652 | +0.257 | 7.5e-28 | 2.9e-15 | yes | docling |
| docling | grobid | 1943 | -0.0009 | -0.005 | 0.8247 | 6.6e-12 | yes | grobid |
| docling | grobid_pp | 1943 | -0.0048 | -0.022 | 0.6701 | 1.2e-06 | yes | grobid_pp |
| docling | mineru_norm | 1940 | +0.0300 | +0.165 | 2.6e-12 | 2.5e-56 | yes | docling |
| docling | olmocr | 1942 | +0.1868 | +0.545 | 1.0e-110 | 1.5e-130 | yes | docling |
| dotsocr | grobid | 1943 | -0.0661 | -0.272 | 5.4e-31 | 1.8e-10 | yes | grobid |
| dotsocr | grobid_pp | 1943 | -0.0699 | -0.264 | 2.2e-29 | 4.5e-12 | yes | grobid_pp |
| dotsocr | mineru_norm | 1940 | -0.0353 | -0.138 | 5.9e-09 | 0.5867 | no | mineru_norm |
| dotsocr | olmocr | 1942 | +0.1218 | +0.336 | 4.1e-46 | 1.9e-54 | yes | dotsocr |
| grobid | grobid_pp | 1943 | -0.0038 | -0.031 | 0.5176 | 0.0224 | yes | grobid_pp |
| grobid | mineru_norm | 1940 | +0.0310 | +0.199 | 2.6e-17 | 4.0e-10 | yes | grobid |
| grobid | olmocr | 1942 | +0.1878 | +0.571 | 8.5e-120 | 2.0e-94 | yes | grobid |
| grobid_pp | mineru_norm | 1940 | +0.0347 | +0.189 | 8.5e-16 | 1.1e-09 | yes | grobid_pp |
| grobid_pp | olmocr | 1942 | +0.1916 | +0.568 | 6.2e-119 | 4.1e-99 | yes | grobid_pp |
| mineru_norm | olmocr | 1939 | +0.1570 | +0.458 | 3.1e-81 | 1.5e-57 | yes | mineru_norm |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
