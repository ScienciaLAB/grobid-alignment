# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by normalized_similarity ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobidpp | 1926 | 0.9209 | [0.9164, 0.9255] | 0.1019 |
| 2 | grobid | 1926 | 0.8961 | [0.8912, 0.9010] | 0.1096 |
| 3 | docling | 1926 | 0.8753 | [0.8671, 0.8836] | 0.1847 |
| 4 | mineru | 1920 | 0.8691 | [0.8640, 0.8742] | 0.1139 |
| 5 | olmocr | 1925 | 0.8633 | [0.8579, 0.8686] | 0.1205 |
| 6 | dotsocr | 1926 | 0.7333 | [0.7214, 0.7451] | 0.2656 |

## Descriptive statistics (mean ± 95% CI margin)

| System | normalized_similarity ↑ | rouge_l ↑ | header_re_order ↑ | paragraph_re_order ↑ | wer ↓ | cer ↓ |
|---|---|---|---|---|---|---|
| docling | 0.875 ± 0.008 | 0.911 ± 0.008 | 0.424 ± 0.025 | 0.626 ± 0.011 | 0.187 ± 0.008 | 0.132 ± 0.009 |
| dotsocr | 0.733 ± 0.012 | 0.810 ± 0.010 | 0.169 ± 0.025 | 0.530 ± 0.015 | 0.332 ± 0.012 | 0.283 ± 0.012 |
| grobid | 0.896 ± 0.005 | 0.932 ± 0.004 | 0.564 ± 0.019 | 0.680 ± 0.009 | 0.168 ± 0.006 | 0.115 ± 0.006 |
| grobidpp | 0.921 ± 0.005 | 0.949 ± 0.004 | 0.582 ± 0.019 | 0.689 ± 0.009 | 0.133 ± 0.005 | 0.084 ± 0.005 |
| mineru | 0.869 ± 0.005 | 0.915 ± 0.004 | 0.217 ± 0.021 | 0.593 ± 0.011 | 0.217 ± 0.006 | 0.148 ± 0.006 |
| olmocr | 0.863 ± 0.005 | 0.918 ± 0.004 | 0.271 ± 0.023 | 0.538 ± 0.015 | 0.210 ± 0.007 | 0.157 ± 0.006 |

## Pairwise significance on normalized_similarity (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1926 | +0.1421 | +0.507 | 8.0e-97 | 1.1e-86 | yes | docling |
| docling | grobid | 1925 | -0.0208 | -0.112 | 3.8e-06 | 0.1073 | no | grobid |
| docling | grobidpp | 1925 | -0.0456 | -0.250 | 2.3e-26 | 3.2e-30 | yes | grobidpp |
| docling | mineru | 1920 | +0.0062 | +0.036 | 0.1175 | 4.3e-40 | yes | docling |
| docling | olmocr | 1925 | +0.0121 | +0.069 | 0.0075 | 2.6e-61 | yes | docling |
| dotsocr | grobid | 1925 | -0.1628 | -0.610 | 3.0e-133 | 6.5e-106 | yes | grobid |
| dotsocr | grobidpp | 1925 | -0.1876 | -0.702 | 1.8e-168 | 1.5e-160 | yes | grobidpp |
| dotsocr | mineru | 1920 | -0.1358 | -0.495 | 2.0e-92 | 1.4e-46 | yes | mineru |
| dotsocr | olmocr | 1925 | -0.1299 | -0.494 | 2.0e-92 | 1.3e-39 | yes | olmocr |
| grobid | grobidpp | 1926 | -0.0248 | -0.478 | 2.2e-87 | 1.1e-118 | yes | grobidpp |
| grobid | mineru | 1919 | +0.0270 | +0.242 | 6.5e-25 | 1.0e-37 | yes | grobid |
| grobid | olmocr | 1924 | +0.0328 | +0.267 | 9.6e-30 | 4.7e-44 | yes | grobid |
| grobidpp | mineru | 1919 | +0.0517 | +0.486 | 1.2e-89 | 1.1e-140 | yes | grobidpp |
| grobidpp | olmocr | 1924 | +0.0576 | +0.480 | 6.1e-88 | 8.9e-128 | yes | grobidpp |
| mineru | olmocr | 1919 | +0.0057 | +0.054 | 0.0360 | 0.0122 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
