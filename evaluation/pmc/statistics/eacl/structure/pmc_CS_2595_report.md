# Statistical significance — pmc_CS_2595

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by sec_f1 ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | dotsocr | 2595 | 0.8863 | [0.8804, 0.8922] | 0.1534 |
| 2 | grobidpp | 2595 | 0.8459 | [0.8405, 0.8512] | 0.1387 |
| 3 | grobid | 2595 | 0.8326 | [0.8272, 0.8380] | 0.1400 |
| 4 | olmocr | 2595 | 0.8052 | [0.7988, 0.8116] | 0.1663 |
| 5 | docling | 2595 | 0.7993 | [0.7918, 0.8067] | 0.1934 |
| 6 | mineru | 2594 | 0.7034 | [0.6919, 0.7148] | 0.2975 |

## Descriptive statistics (mean ± 95% CI margin)

| System | sec_precision ↑ | sec_recall ↑ | sec_f1 ↑ | sec_order_tau ↑ | para_assign_acc ↑ | para_within_tau ↑ | para_precision ↑ | para_recall ↑ |
|---|---|---|---|---|---|---|---|---|
| docling | 0.826 ± 0.008 | 0.789 ± 0.008 | 0.799 ± 0.007 | 0.999 ± 0.000 | 0.987 ± 0.002 | 0.996 ± 0.001 | 0.595 ± 0.007 | 0.912 ± 0.004 |
| dotsocr | 0.886 ± 0.007 | 0.906 ± 0.006 | 0.886 ± 0.006 | 0.632 ± 0.014 | 0.908 ± 0.006 | 1.000 ± 0.000 | 0.564 ± 0.007 | 0.939 ± 0.003 |
| grobid | 0.761 ± 0.006 | 0.943 ± 0.005 | 0.833 ± 0.005 | 0.997 ± 0.001 | 0.970 ± 0.003 | 0.999 ± 0.001 | 0.768 ± 0.006 | 0.814 ± 0.006 |
| grobidpp | 0.781 ± 0.006 | 0.944 ± 0.005 | 0.846 ± 0.005 | 0.998 ± 0.001 | 0.980 ± 0.003 | 0.999 ± 0.001 | 0.801 ± 0.005 | 0.910 ± 0.005 |
| mineru | 0.685 ± 0.011 | 0.729 ± 0.012 | 0.703 ± 0.011 | 0.999 ± 0.001 | 0.995 ± 0.002 | 1.000 ± 0.000 | 0.568 ± 0.006 | 0.877 ± 0.005 |
| olmocr | 0.859 ± 0.007 | 0.785 ± 0.007 | 0.805 ± 0.006 | 0.999 ± 0.001 | 0.967 ± 0.004 | 1.000 ± 0.000 | 0.709 ± 0.006 | 0.908 ± 0.004 |

## Pairwise significance on sec_f1 (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 2595 | -0.0870 | -0.430 | 1.1e-96 | 5.8e-97 | yes | dotsocr |
| docling | grobid | 2595 | -0.0333 | -0.148 | 1.6e-13 | 4.5e-10 | yes | grobid |
| docling | grobidpp | 2595 | -0.0466 | -0.211 | 7.8e-26 | 2.6e-23 | yes | grobidpp |
| docling | mineru | 2594 | +0.0959 | +0.341 | 3.9e-63 | 5.2e-52 | yes | docling |
| docling | olmocr | 2595 | -0.0059 | -0.026 | 0.1783 | 0.5761 | no | olmocr |
| dotsocr | grobid | 2595 | +0.0537 | +0.354 | 1.7e-67 | 4.6e-140 | yes | dotsocr |
| dotsocr | grobidpp | 2595 | +0.0404 | +0.278 | 5.0e-43 | 4.9e-114 | yes | dotsocr |
| dotsocr | mineru | 2594 | +0.1829 | +0.795 | 8.1e-277 | <1e-300 | yes | dotsocr |
| dotsocr | olmocr | 2595 | +0.0811 | +0.449 | 2.5e-104 | 3.6e-146 | yes | dotsocr |
| grobid | grobidpp | 2595 | -0.0133 | -0.316 | 9.5e-55 | 6.4e-66 | yes | grobidpp |
| grobid | mineru | 2594 | +0.1292 | +0.504 | 1.1e-128 | 6.0e-111 | yes | grobid |
| grobid | olmocr | 2595 | +0.0274 | +0.141 | 1.8e-12 | 7.2e-26 | yes | grobid |
| grobidpp | mineru | 2594 | +0.1425 | +0.574 | 2.4e-161 | 1.5e-158 | yes | grobidpp |
| grobidpp | olmocr | 2595 | +0.0407 | +0.213 | 3.9e-26 | 2.3e-54 | yes | grobidpp |
| mineru | olmocr | 2594 | -0.1018 | -0.326 | 7.3e-58 | 2.2e-29 | yes | olmocr |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
