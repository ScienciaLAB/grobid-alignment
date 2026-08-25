# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by normalized_similarity ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobidpp | 1943 | 0.9210 | [0.9165, 0.9255] | 0.1015 |
| 2 | grobid | 1943 | 0.8963 | [0.8914, 0.9012] | 0.1093 |
| 3 | docling | 1943 | 0.8750 | [0.8667, 0.8832] | 0.1852 |
| 4 | mineru | 1937 | 0.8688 | [0.8636, 0.8739] | 0.1156 |
| 5 | olmocr | 1942 | 0.8630 | [0.8576, 0.8684] | 0.1219 |
| 6 | dotsocr | 1943 | 0.7333 | [0.7215, 0.7451] | 0.2657 |

## Descriptive statistics (mean ± 95% CI margin)

| System | normalized_similarity ↑ | rouge_l ↑ | header_re_order ↑ | paragraph_re_order ↑ | wer ↓ | cer ↓ |
|---|---|---|---|---|---|---|
| docling | 0.875 ± 0.008 | 0.910 ± 0.008 | 0.424 ± 0.025 | 0.626 ± 0.011 | 0.187 ± 0.008 | 0.132 ± 0.008 |
| dotsocr | 0.733 ± 0.012 | 0.810 ± 0.010 | 0.169 ± 0.025 | 0.531 ± 0.014 | 0.332 ± 0.012 | 0.283 ± 0.012 |
| grobid | 0.896 ± 0.005 | 0.931 ± 0.004 | 0.565 ± 0.019 | 0.681 ± 0.009 | 0.167 ± 0.006 | 0.114 ± 0.006 |
| grobidpp | 0.921 ± 0.004 | 0.948 ± 0.004 | 0.583 ± 0.019 | 0.690 ± 0.009 | 0.133 ± 0.005 | 0.084 ± 0.005 |
| mineru | 0.869 ± 0.005 | 0.914 ± 0.004 | 0.218 ± 0.021 | 0.594 ± 0.011 | 0.218 ± 0.006 | 0.148 ± 0.006 |
| olmocr | 0.863 ± 0.005 | 0.917 ± 0.004 | 0.272 ± 0.023 | 0.539 ± 0.014 | 0.211 ± 0.007 | 0.157 ± 0.006 |

## Pairwise significance on normalized_similarity (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1943 | +0.1417 | +0.507 | 1.3e-97 | 1.8e-87 | yes | docling |
| docling | grobid | 1942 | -0.0214 | -0.115 | 1.9e-06 | 0.1310 | no | grobid |
| docling | grobidpp | 1942 | -0.0461 | -0.251 | 8.3e-27 | 2.8e-30 | yes | grobidpp |
| docling | mineru | 1937 | +0.0062 | +0.036 | 0.1165 | 5.9e-40 | yes | docling |
| docling | olmocr | 1942 | +0.0120 | +0.069 | 0.0076 | 4.1e-61 | yes | docling |
| dotsocr | grobid | 1942 | -0.1630 | -0.610 | 1.5e-134 | 8.9e-107 | yes | grobid |
| dotsocr | grobidpp | 1942 | -0.1877 | -0.701 | 9.0e-170 | 9.8e-162 | yes | grobidpp |
| dotsocr | mineru | 1937 | -0.1354 | -0.495 | 3.9e-93 | 4.5e-47 | yes | mineru |
| dotsocr | olmocr | 1942 | -0.1296 | -0.495 | 2.6e-93 | 1.9e-40 | yes | olmocr |
| grobid | grobidpp | 1943 | -0.0247 | -0.477 | 1.6e-87 | 1.1e-117 | yes | grobidpp |
| grobid | mineru | 1936 | +0.0276 | +0.242 | 4.6e-25 | 6.1e-38 | yes | grobid |
| grobid | olmocr | 1941 | +0.0333 | +0.267 | 5.4e-30 | 1.4e-44 | yes | grobid |
| grobidpp | mineru | 1936 | +0.0522 | +0.480 | 3.2e-88 | 5.0e-141 | yes | grobidpp |
| grobidpp | olmocr | 1941 | +0.0580 | +0.477 | 1.6e-87 | 2.5e-128 | yes | grobidpp |
| mineru | olmocr | 1936 | +0.0056 | +0.053 | 0.0377 | 0.0133 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
