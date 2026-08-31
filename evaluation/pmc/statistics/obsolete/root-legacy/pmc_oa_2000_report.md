# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobid_pp, mineru, mineru_norm, olmocr

## Ranking by normalized_similarity ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | grobid_pp | 1943 | 0.8300 | [0.8224, 0.8375] | 0.1702 |
| 2 | grobid | 1943 | 0.8222 | [0.8144, 0.8300] | 0.1751 |
| 3 | docling | 1943 | 0.7942 | [0.7842, 0.8042] | 0.2249 |
| 4 | olmocr | 1942 | 0.7806 | [0.7718, 0.7894] | 0.1970 |
| 5 | mineru_norm | 1936 | 0.7758 | [0.7671, 0.7846] | 0.1958 |
| 6 | dotsocr | 1943 | 0.7151 | [0.7038, 0.7265] | 0.2557 |
| 7 | mineru | 1935 | 0.6592 | [0.6493, 0.6691] | 0.2219 |

## Descriptive statistics (mean ± 95% CI margin)

| System | normalized_similarity ↑ | rouge_l ↑ | header_re_order ↑ | paragraph_re_order ↑ | wer ↓ | cer ↓ |
|---|---|---|---|---|---|---|
| docling | 0.794 ± 0.010 | 0.910 ± 0.008 | 0.424 ± 0.025 | 0.626 ± 0.011 | 0.200 ± 0.009 | 0.346 ± 0.014 |
| dotsocr | 0.715 ± 0.011 | 0.866 ± 0.006 | 0.207 ± 0.025 | 0.640 ± 0.011 | 0.342 ± 0.013 | 0.473 ± 0.016 |
| grobid | 0.822 ± 0.008 | 0.931 ± 0.004 | 0.425 ± 0.018 | 0.685 ± 0.009 | 0.185 ± 0.007 | 0.320 ± 0.012 |
| grobid_pp | 0.830 ± 0.008 | 0.936 ± 0.004 | 0.576 ± 0.019 | 0.684 ± 0.009 | 0.173 ± 0.006 | 0.304 ± 0.012 |
| mineru | 0.659 ± 0.010 | 0.888 ± 0.004 | 0.216 ± 0.021 | 0.583 ± 0.011 | 0.359 ± 0.009 | 0.604 ± 0.014 |
| mineru_norm | 0.776 ± 0.009 | 0.914 ± 0.004 | 0.218 ± 0.021 | 0.594 ± 0.011 | 0.230 ± 0.007 | 0.406 ± 0.013 |
| olmocr | 0.781 ± 0.009 | 0.891 ± 0.006 | 0.175 ± 0.025 | 0.443 ± 0.015 | 0.275 ± 0.010 | 0.416 ± 0.014 |

## Pairwise significance on normalized_similarity (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1943 | +0.0791 | +0.301 | 1.8e-37 | 1.5e-31 | yes | docling |
| docling | grobid | 1943 | -0.0280 | -0.129 | 8.2e-08 | 0.0010 | yes | grobid |
| docling | grobid_pp | 1943 | -0.0357 | -0.168 | 1.2e-12 | 1.7e-09 | yes | grobid_pp |
| docling | mineru | 1935 | +0.1349 | +0.565 | 2.2e-117 | 1.3e-165 | yes | docling |
| docling | mineru_norm | 1936 | +0.0186 | +0.090 | 0.0003 | 3.2e-26 | yes | docling |
| docling | olmocr | 1942 | +0.0136 | +0.062 | 0.0118 | 1.8e-13 | yes | docling |
| dotsocr | grobid | 1943 | -0.1071 | -0.410 | 2.4e-66 | 3.5e-58 | yes | grobid |
| dotsocr | grobid_pp | 1943 | -0.1148 | -0.441 | 1.1e-75 | 3.1e-69 | yes | grobid_pp |
| dotsocr | mineru | 1935 | +0.0570 | +0.190 | 7.6e-16 | 6.0e-30 | yes | dotsocr |
| dotsocr | mineru_norm | 1936 | -0.0600 | -0.225 | 1.3e-21 | 1.4e-07 | yes | mineru_norm |
| dotsocr | olmocr | 1942 | -0.0652 | -0.251 | 1.4e-26 | 2.0e-12 | yes | olmocr |
| grobid | grobid_pp | 1943 | -0.0078 | -0.095 | 0.0001 | 0.0611 | no | grobid_pp |
| grobid | mineru | 1935 | +0.1629 | +0.700 | 1.4e-168 | 1.1e-179 | yes | grobid |
| grobid | mineru_norm | 1936 | +0.0463 | +0.236 | 1.4e-23 | 3.7e-41 | yes | grobid |
| grobid | olmocr | 1942 | +0.0415 | +0.212 | 2.2e-19 | 1.9e-26 | yes | grobid |
| grobid_pp | mineru | 1935 | +0.1707 | +0.752 | 2.7e-189 | 1.1e-195 | yes | grobid_pp |
| grobid_pp | mineru_norm | 1936 | +0.0540 | +0.281 | 7.9e-33 | 5.7e-58 | yes | grobid_pp |
| grobid_pp | olmocr | 1942 | +0.0493 | +0.260 | 2.3e-28 | 1.8e-38 | yes | grobid_pp |
| mineru | mineru_norm | 1934 | -0.1163 | -0.779 | 2.7e-200 | 2.0e-250 | yes | mineru_norm |
| mineru | olmocr | 1934 | -0.1212 | -0.542 | 3.5e-109 | 1.5e-120 | yes | olmocr |
| mineru_norm | olmocr | 1935 | -0.0045 | -0.023 | 0.3204 | 0.4170 | no | olmocr |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
