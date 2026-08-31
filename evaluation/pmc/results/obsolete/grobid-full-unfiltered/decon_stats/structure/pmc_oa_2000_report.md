# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by sec_f1 ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobidpp | 1926 | 0.8662 | [0.8600, 0.8724] | 0.1391 |
| 2 | grobid | 1926 | 0.8546 | [0.8482, 0.8611] | 0.1449 |
| 3 | docling | 1926 | 0.8245 | [0.8153, 0.8337] | 0.2061 |
| 4 | mineru | 1923 | 0.7943 | [0.7863, 0.8023] | 0.1794 |
| 5 | dotsocr | 1926 | 0.7591 | [0.7478, 0.7704] | 0.2528 |
| 6 | olmocr | 1925 | 0.6372 | [0.6223, 0.6522] | 0.3338 |

## Descriptive statistics (mean ± 95% CI margin)

| System | sec_precision ↑ | sec_recall ↑ | sec_f1 ↑ | sec_order_tau ↑ | para_assign_acc ↑ | para_within_tau ↑ | para_precision ↑ | para_recall ↑ |
|---|---|---|---|---|---|---|---|---|
| docling | 0.859 ± 0.009 | 0.827 ± 0.011 | 0.825 ± 0.009 | 0.986 ± 0.003 | 0.980 ± 0.003 | 0.999 ± 0.001 | 0.680 ± 0.007 | 0.936 ± 0.008 |
| dotsocr | 0.916 ± 0.006 | 0.713 ± 0.013 | 0.759 ± 0.011 | 0.960 ± 0.006 | 0.987 ± 0.003 | 1.000 ± 0.000 | 0.474 ± 0.011 | 0.743 ± 0.013 |
| grobid | 0.869 ± 0.008 | 0.863 ± 0.007 | 0.855 ± 0.006 | 0.987 ± 0.002 | 0.961 ± 0.004 | 0.999 ± 0.001 | 0.846 ± 0.006 | 0.885 ± 0.005 |
| grobidpp | 0.888 ± 0.007 | 0.864 ± 0.007 | 0.866 ± 0.006 | 0.987 ± 0.002 | 0.971 ± 0.004 | 0.998 ± 0.001 | 0.881 ± 0.005 | 0.903 ± 0.005 |
| mineru | 0.822 ± 0.006 | 0.804 ± 0.010 | 0.794 ± 0.008 | 0.980 ± 0.003 | 0.987 ± 0.002 | 1.000 ± 0.000 | 0.714 ± 0.007 | 0.972 ± 0.004 |
| olmocr | 0.630 ± 0.014 | 0.701 ± 0.017 | 0.637 ± 0.015 | 0.974 ± 0.007 | 0.930 ± 0.006 | 1.000 ± 0.001 | 0.661 ± 0.007 | 0.959 ± 0.004 |

## Pairwise significance on sec_f1 (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1926 | +0.0654 | +0.257 | 9.8e-28 | 1.5e-15 | yes | docling |
| docling | grobid | 1926 | -0.0301 | -0.143 | 8.7e-10 | 0.0011 | yes | grobid |
| docling | grobidpp | 1926 | -0.0417 | -0.200 | 1.3e-17 | 2.6e-11 | yes | grobidpp |
| docling | mineru | 1923 | +0.0303 | +0.166 | 1.4e-12 | 9.9e-57 | yes | docling |
| docling | olmocr | 1925 | +0.1872 | +0.545 | 6.5e-110 | 7.5e-130 | yes | docling |
| dotsocr | grobid | 1926 | -0.0955 | -0.372 | 2.5e-55 | 2.1e-36 | yes | grobid |
| dotsocr | grobidpp | 1926 | -0.1071 | -0.420 | 4.7e-69 | 3.0e-49 | yes | grobidpp |
| dotsocr | mineru | 1923 | -0.0352 | -0.137 | 2.1e-09 | 0.5630 | no | mineru |
| dotsocr | olmocr | 1925 | +0.1220 | +0.336 | 6.5e-46 | 5.9e-54 | yes | dotsocr |
| grobid | grobidpp | 1926 | -0.0116 | -0.215 | 5.7e-20 | 7.9e-23 | yes | grobidpp |
| grobid | mineru | 1923 | +0.0604 | +0.340 | 9.6e-47 | 3.0e-47 | yes | grobid |
| grobid | olmocr | 1925 | +0.2173 | +0.660 | 4.0e-152 | 2.3e-151 | yes | grobid |
| grobidpp | mineru | 1923 | +0.0720 | +0.421 | 4.7e-69 | 4.0e-69 | yes | grobidpp |
| grobidpp | olmocr | 1925 | +0.2289 | +0.690 | 8.5e-164 | 5.6e-166 | yes | grobidpp |
| mineru | olmocr | 1922 | +0.1571 | +0.458 | 2.0e-80 | 6.6e-57 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
