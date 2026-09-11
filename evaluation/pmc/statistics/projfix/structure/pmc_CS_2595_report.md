# Statistical significance — pmc_CS_2595

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by sec_f1 ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobidpp | 2595 | 0.8808 | [0.8763, 0.8853] | 0.1169 |
| 2 | grobid | 2595 | 0.8686 | [0.8640, 0.8732] | 0.1199 |
| 3 | dotsocr | 2595 | 0.7985 | [0.7923, 0.8048] | 0.1629 |
| 4 | mineru | 2594 | 0.7218 | [0.7150, 0.7286] | 0.1763 |
| 5 | olmocr | 2595 | 0.7048 | [0.6980, 0.7117] | 0.1782 |
| 6 | docling | 2595 | 0.6839 | [0.6761, 0.6917] | 0.2026 |

## Descriptive statistics (mean ± 95% CI margin)

| System | sec_precision ↑ | sec_recall ↑ | sec_f1 ↑ | sec_order_tau ↑ | para_assign_acc ↑ | para_within_tau ↑ | para_precision ↑ | para_recall ↑ |
|---|---|---|---|---|---|---|---|---|
| docling | 0.841 ± 0.008 | 0.599 ± 0.008 | 0.684 ± 0.008 | 0.999 ± 0.001 | 0.987 ± 0.003 | 0.996 ± 0.001 | 0.633 ± 0.007 | 0.874 ± 0.005 |
| dotsocr | 0.974 ± 0.004 | 0.702 ± 0.008 | 0.798 ± 0.006 | 0.996 ± 0.002 | 0.990 ± 0.003 | 1.000 ± 0.000 | 0.760 ± 0.005 | 0.972 ± 0.003 |
| grobid | 0.916 ± 0.005 | 0.840 ± 0.005 | 0.869 ± 0.005 | 0.984 ± 0.002 | 0.971 ± 0.003 | 0.999 ± 0.001 | 0.875 ± 0.005 | 0.831 ± 0.005 |
| grobidpp | 0.939 ± 0.005 | 0.841 ± 0.005 | 0.881 ± 0.004 | 0.984 ± 0.002 | 0.980 ± 0.003 | 0.999 ± 0.001 | 0.901 ± 0.005 | 0.917 ± 0.005 |
| mineru | 0.892 ± 0.006 | 0.630 ± 0.008 | 0.722 ± 0.007 | 0.999 ± 0.000 | 0.992 ± 0.003 | 1.000 ± 0.000 | 0.796 ± 0.005 | 0.885 ± 0.005 |
| olmocr | 0.902 ± 0.007 | 0.607 ± 0.007 | 0.705 ± 0.007 | 0.999 ± 0.001 | 0.959 ± 0.004 | 1.000 ± 0.000 | 0.879 ± 0.005 | 0.939 ± 0.003 |

## Pairwise significance on sec_f1 (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 2595 | -0.1147 | -0.687 | 3.4e-219 | 2.3e-225 | yes | dotsocr |
| docling | grobid | 2595 | -0.1847 | -0.929 | <1e-300 | <1e-300 | yes | grobid |
| docling | grobidpp | 2595 | -0.1969 | -1.026 | <1e-300 | <1e-300 | yes | grobidpp |
| docling | mineru | 2594 | -0.0381 | -0.303 | 4.1e-51 | 9.1e-80 | yes | mineru |
| docling | olmocr | 2595 | -0.0210 | -0.111 | 3.3e-08 | 1.3e-05 | yes | olmocr |
| dotsocr | grobid | 2595 | -0.0700 | -0.436 | 1.1e-99 | 2.8e-152 | yes | grobid |
| dotsocr | grobidpp | 2595 | -0.0822 | -0.538 | 7.0e-145 | 3.1e-235 | yes | grobidpp |
| dotsocr | mineru | 2594 | +0.0767 | +0.659 | 1.6e-204 | 1.5e-194 | yes | dotsocr |
| dotsocr | olmocr | 2595 | +0.0937 | +0.722 | 1.2e-237 | 1.0e-278 | yes | dotsocr |
| grobid | grobidpp | 2595 | -0.0122 | -0.317 | 2.0e-55 | 1.2e-67 | yes | grobidpp |
| grobid | mineru | 2594 | +0.1467 | +0.821 | 1.1e-291 | 1.2e-285 | yes | grobid |
| grobid | olmocr | 2595 | +0.1637 | +0.954 | <1e-300 | <1e-300 | yes | grobid |
| grobidpp | mineru | 2594 | +0.1589 | +0.927 | <1e-300 | <1e-300 | yes | grobidpp |
| grobidpp | olmocr | 2595 | +0.1760 | +1.066 | <1e-300 | <1e-300 | yes | grobidpp |
| mineru | olmocr | 2594 | +0.0171 | +0.106 | 6.9e-08 | 1.1e-09 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
