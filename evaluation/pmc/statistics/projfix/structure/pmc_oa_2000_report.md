# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by sec_f1 ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | dotsocr | 1926 | 0.8961 | [0.8893, 0.9030] | 0.1530 |
| 2 | grobidpp | 1926 | 0.8717 | [0.8655, 0.8779] | 0.1389 |
| 3 | mineru | 1923 | 0.8628 | [0.8551, 0.8705] | 0.1718 |
| 4 | grobid | 1926 | 0.8601 | [0.8536, 0.8666] | 0.1452 |
| 5 | docling | 1926 | 0.8382 | [0.8291, 0.8474] | 0.2052 |
| 6 | olmocr | 1925 | 0.8139 | [0.8064, 0.8215] | 0.1678 |

## Descriptive statistics (mean ± 95% CI margin)

| System | sec_precision ↑ | sec_recall ↑ | sec_f1 ↑ | sec_order_tau ↑ | para_assign_acc ↑ | para_within_tau ↑ | para_precision ↑ | para_recall ↑ |
|---|---|---|---|---|---|---|---|---|
| docling | 0.872 ± 0.009 | 0.839 ± 0.011 | 0.838 ± 0.009 | 0.988 ± 0.002 | 0.977 ± 0.003 | 0.999 ± 0.001 | 0.685 ± 0.007 | 0.932 ± 0.008 |
| dotsocr | 0.939 ± 0.006 | 0.881 ± 0.009 | 0.896 ± 0.007 | 0.934 ± 0.008 | 0.983 ± 0.003 | 1.000 ± 0.000 | 0.658 ± 0.005 | 0.959 ± 0.004 |
| grobid | 0.875 ± 0.008 | 0.868 ± 0.007 | 0.860 ± 0.006 | 0.987 ± 0.002 | 0.960 ± 0.004 | 0.999 ± 0.001 | 0.850 ± 0.006 | 0.885 ± 0.005 |
| grobidpp | 0.894 ± 0.007 | 0.869 ± 0.007 | 0.872 ± 0.006 | 0.987 ± 0.002 | 0.970 ± 0.004 | 0.998 ± 0.001 | 0.885 ± 0.005 | 0.903 ± 0.005 |
| mineru | 0.941 ± 0.006 | 0.831 ± 0.010 | 0.863 ± 0.008 | 0.987 ± 0.002 | 0.988 ± 0.002 | 1.000 ± 0.000 | 0.849 ± 0.005 | 0.970 ± 0.004 |
| olmocr | 0.881 ± 0.007 | 0.786 ± 0.009 | 0.814 ± 0.007 | 0.993 ± 0.001 | 0.970 ± 0.004 | 0.999 ± 0.001 | 0.805 ± 0.006 | 0.935 ± 0.004 |

## Pairwise significance on sec_f1 (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1926 | -0.0579 | -0.362 | 2.9e-52 | 5.1e-104 | yes | dotsocr |
| docling | grobid | 1926 | -0.0218 | -0.103 | 1.8e-05 | 1.0000 | no | grobid |
| docling | grobidpp | 1926 | -0.0335 | -0.163 | 9.6e-12 | 0.0011 | yes | grobidpp |
| docling | mineru | 1923 | -0.0245 | -0.136 | 1.3e-08 | 2.6e-10 | yes | mineru |
| docling | olmocr | 1925 | +0.0242 | +0.127 | 1.1e-07 | 2.7e-36 | yes | docling |
| dotsocr | grobid | 1926 | +0.0361 | +0.226 | 1.3e-21 | 1.4e-48 | yes | dotsocr |
| dotsocr | grobidpp | 1926 | +0.0244 | +0.158 | 3.4e-11 | 3.8e-34 | yes | dotsocr |
| dotsocr | mineru | 1923 | +0.0334 | +0.326 | 4.2e-43 | 6.8e-42 | yes | dotsocr |
| dotsocr | olmocr | 1925 | +0.0821 | +0.644 | 5.2e-146 | 7.3e-160 | yes | dotsocr |
| grobid | grobidpp | 1926 | -0.0116 | -0.216 | 5.3e-20 | 3.4e-23 | yes | grobidpp |
| grobid | mineru | 1923 | -0.0026 | -0.015 | 0.5150 | 0.0018 | yes | mineru |
| grobid | olmocr | 1925 | +0.0461 | +0.262 | 1.4e-28 | 4.3e-33 | yes | grobid |
| grobidpp | mineru | 1923 | +0.0090 | +0.052 | 0.0435 | 1.0000 | no | grobidpp |
| grobidpp | olmocr | 1925 | +0.0577 | +0.342 | 3.9e-47 | 3.3e-51 | yes | grobidpp |
| mineru | olmocr | 1922 | +0.0488 | +0.307 | 1.9e-38 | 2.4e-56 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
