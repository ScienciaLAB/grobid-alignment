# Statistical significance — pmc_CS_2595

Systems compared: docling, dotsocr, grobid, grobid_pp, mineru_norm, olmocr

## Ranking by sec_f1 ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | dotsocr | 2595 | 0.8863 | [0.8804, 0.8922] | 0.1534 |
| 2 | grobid_pp | 2595 | 0.8204 | [0.8143, 0.8264] | 0.1573 |
| 3 | olmocr | 2595 | 0.8052 | [0.7988, 0.8116] | 0.1663 |
| 4 | docling | 2595 | 0.7993 | [0.7918, 0.8067] | 0.1934 |
| 5 | grobid | 2595 | 0.7803 | [0.7751, 0.7854] | 0.1344 |
| 6 | mineru_norm | 2594 | 0.7034 | [0.6919, 0.7148] | 0.2975 |

## Descriptive statistics (mean ± 95% CI margin)

| System | sec_precision ↑ | sec_recall ↑ | sec_f1 ↑ | sec_order_tau ↑ | para_assign_acc ↑ | para_within_tau ↑ | para_precision ↑ | para_recall ↑ |
|---|---|---|---|---|---|---|---|---|
| docling | 0.826 ± 0.008 | 0.789 ± 0.008 | 0.799 ± 0.007 | 0.999 ± 0.000 | 0.987 ± 0.002 | 0.996 ± 0.001 | 0.595 ± 0.007 | 0.912 ± 0.004 |
| dotsocr | 0.886 ± 0.007 | 0.906 ± 0.006 | 0.886 ± 0.006 | 0.632 ± 0.014 | 0.908 ± 0.006 | 1.000 ± 0.000 | 0.564 ± 0.007 | 0.939 ± 0.003 |
| grobid | 0.729 ± 0.006 | 0.866 ± 0.005 | 0.780 ± 0.005 | 0.995 ± 0.001 | 0.945 ± 0.004 | 0.985 ± 0.003 | 0.633 ± 0.007 | 0.833 ± 0.006 |
| grobid_pp | 0.795 ± 0.008 | 0.890 ± 0.006 | 0.820 ± 0.006 | 0.998 ± 0.001 | 0.857 ± 0.007 | 0.996 ± 0.001 | 0.737 ± 0.008 | 0.887 ± 0.006 |
| mineru_norm | 0.685 ± 0.011 | 0.729 ± 0.012 | 0.703 ± 0.011 | 0.999 ± 0.001 | 0.995 ± 0.002 | 1.000 ± 0.000 | 0.568 ± 0.006 | 0.877 ± 0.005 |
| olmocr | 0.859 ± 0.007 | 0.785 ± 0.007 | 0.805 ± 0.006 | 0.999 ± 0.001 | 0.967 ± 0.004 | 1.000 ± 0.000 | 0.709 ± 0.006 | 0.908 ± 0.004 |

## Pairwise significance on sec_f1 (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 2595 | -0.0870 | -0.430 | 1.1e-96 | 7.8e-97 | yes | dotsocr |
| docling | grobid | 2595 | +0.0190 | +0.090 | 1.4e-05 | 8.1e-13 | yes | docling |
| docling | grobid_pp | 2595 | -0.0211 | -0.117 | 1.2e-08 | 2.5e-14 | yes | grobid_pp |
| docling | mineru_norm | 2594 | +0.0959 | +0.341 | 3.9e-63 | 7.9e-52 | yes | docling |
| docling | olmocr | 2595 | -0.0059 | -0.026 | 0.1783 | 0.5761 | no | olmocr |
| dotsocr | grobid | 2595 | +0.1060 | +0.645 | 2.8e-197 | 1.2e-223 | yes | dotsocr |
| dotsocr | grobid_pp | 2595 | +0.0659 | +0.342 | 2.5e-63 | 1.5e-94 | yes | dotsocr |
| dotsocr | mineru_norm | 2594 | +0.1829 | +0.795 | 8.1e-277 | <1e-300 | yes | dotsocr |
| dotsocr | olmocr | 2595 | +0.0811 | +0.449 | 2.7e-104 | 3.6e-146 | yes | dotsocr |
| grobid | grobid_pp | 2595 | -0.0401 | -0.267 | 5.4e-40 | 3.4e-51 | yes | grobid_pp |
| grobid | mineru_norm | 2594 | +0.0769 | +0.287 | 1.2e-45 | 1.2e-08 | yes | grobid |
| grobid | olmocr | 2595 | -0.0249 | -0.128 | 4.1e-10 | 9.5e-20 | yes | olmocr |
| grobid_pp | mineru_norm | 2594 | +0.1170 | +0.412 | 2.3e-89 | 1.5e-83 | yes | grobid_pp |
| grobid_pp | olmocr | 2595 | +0.0152 | +0.072 | 0.0005 | 0.0016 | yes | grobid_pp |
| mineru_norm | olmocr | 2594 | -0.1018 | -0.326 | 7.3e-58 | 3.0e-29 | yes | olmocr |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
