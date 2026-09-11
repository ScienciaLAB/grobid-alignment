# Statistical significance — pmc_oa_2000

Systems compared: docling, dotsocr, grobid, grobidpp, mineru, olmocr

## Ranking by normalized_similarity ↑ (mean ± 95% CI)

| Rank | System | n | mean | 95% CI | std |
|---|---|---|---|---|---|
| 1 | mineru | 1923 | 0.9416 | [0.9374, 0.9457] | 0.0931 |
| 2 | grobidpp | 1926 | 0.9352 | [0.9309, 0.9394] | 0.0953 |
| 3 | dotsocr | 1926 | 0.9100 | [0.9043, 0.9157] | 0.1276 |
| 4 | grobid | 1926 | 0.9097 | [0.9050, 0.9144] | 0.1053 |
| 5 | docling | 1926 | 0.9034 | [0.8957, 0.9111] | 0.1725 |
| 6 | olmocr | 1925 | 0.8988 | [0.8943, 0.9034] | 0.1019 |

## Descriptive statistics (mean ± 95% CI margin)

| System | normalized_similarity ↑ | rouge_l ↑ | header_re_order ↑ | paragraph_re_order ↑ | wer ↓ | cer ↓ |
|---|---|---|---|---|---|---|
| docling | 0.903 ± 0.008 | 0.926 ± 0.008 | 0.439 ± 0.025 | 0.635 ± 0.011 | 0.143 ± 0.008 | 0.102 ± 0.008 |
| dotsocr | 0.910 ± 0.006 | 0.943 ± 0.004 | 0.554 ± 0.026 | 0.736 ± 0.011 | 0.111 ± 0.007 | 0.101 ± 0.007 |
| grobid | 0.910 ± 0.005 | 0.935 ± 0.004 | 0.563 ± 0.019 | 0.697 ± 0.009 | 0.136 ± 0.006 | 0.100 ± 0.005 |
| grobidpp | 0.935 ± 0.004 | 0.952 ± 0.004 | 0.581 ± 0.019 | 0.706 ± 0.009 | 0.100 ± 0.005 | 0.069 ± 0.005 |
| mineru | 0.942 ± 0.004 | 0.957 ± 0.004 | 0.485 ± 0.025 | 0.657 ± 0.012 | 0.099 ± 0.005 | 0.066 ± 0.005 |
| olmocr | 0.899 ± 0.005 | 0.939 ± 0.004 | 0.416 ± 0.024 | 0.660 ± 0.011 | 0.125 ± 0.006 | 0.117 ± 0.006 |

## Pairwise significance on normalized_similarity (paired, Holm-corrected)

Wilcoxon signed-rank on the documents both systems processed. `sig` = Holm-adjusted p < 0.05.

| A | B | n | mean(A−B) | Cohen dz | t p (Holm) | Wilcoxon p (Holm) | sig | better |
|---|---|---|---|---|---|---|---|---|
| docling | dotsocr | 1926 | -0.0065 | -0.034 | 0.4755 | 0.0011 | yes | dotsocr |
| docling | grobid | 1926 | -0.0063 | -0.036 | 0.4755 | 7.4e-10 | yes | grobid |
| docling | grobidpp | 1926 | -0.0317 | -0.185 | 6.7e-15 | 1.1e-24 | yes | grobidpp |
| docling | mineru | 1923 | -0.0381 | -0.227 | 7.1e-22 | 3.3e-70 | yes | mineru |
| docling | olmocr | 1925 | +0.0046 | +0.026 | 0.5067 | 2.1e-42 | yes | docling |
| dotsocr | grobid | 1926 | +0.0002 | +0.002 | 0.9377 | 3.5e-08 | yes | dotsocr |
| dotsocr | grobidpp | 1926 | -0.0252 | -0.196 | 1.5e-16 | 1.2e-08 | yes | grobidpp |
| dotsocr | mineru | 1923 | -0.0316 | -0.267 | 1.2e-29 | 2.0e-31 | yes | mineru |
| dotsocr | olmocr | 1925 | +0.0111 | +0.084 | 0.0014 | 4.3e-45 | yes | dotsocr |
| grobid | grobidpp | 1926 | -0.0254 | -0.479 | 2.6e-87 | 5.7e-119 | yes | grobidpp |
| grobid | mineru | 1923 | -0.0317 | -0.330 | 4.9e-44 | 1.9e-71 | yes | mineru |
| grobid | olmocr | 1925 | +0.0109 | +0.101 | 6.8e-05 | 8.9e-11 | yes | grobid |
| grobidpp | mineru | 1923 | -0.0064 | -0.070 | 0.0105 | 6.8e-08 | yes | mineru |
| grobidpp | olmocr | 1925 | +0.0363 | +0.364 | 6.7e-53 | 3.6e-97 | yes | grobidpp |
| mineru | olmocr | 1922 | +0.0427 | +0.470 | 3.7e-84 | 8.8e-141 | yes | mineru |

_Effect size guide (|dz|): 0.2 small, 0.5 medium, 0.8 large. A significant p with a tiny dz means a reliable but small difference._
